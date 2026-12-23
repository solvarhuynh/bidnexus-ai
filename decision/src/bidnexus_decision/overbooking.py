"""Chance-constrained bid portfolio ("overbooking") solved as a sample average on CP-SAT.

A contractor wins only a fraction of the tenders it submits, so submitting exactly what fits
the crew leaves capacity idle. This module samples seeded win/loss scenarios, picks at most one
price option per opportunity and maximizes expected profit while the share of scenarios in
which won work exceeds capacity (after standby backup) stays at or below ``alpha_bps``.
"""

from collections import defaultdict
from random import Random
from time import perf_counter
from typing import Annotated, Literal, Self

from bidnexus_contracts.models import BasisPoints, Contract, EligibilityStatus
from ortools.sat.python import cp_model
from pydantic import Field, model_validator

from bidnexus_decision.portfolio import (
    BidId,
    Money,
    ResourceKey,
    ResourceUnits,
    SolverStatus,
    floor_price,
)

Probability = Annotated[int, Field(strict=True, ge=0, le=10_000)]
OptionId = Annotated[str, Field(min_length=1, max_length=40)]
ExclusionReason = Literal[
    "eligibility_not_pass",
    "minimum_margin",
    "non_positive_expected_profit",
    "capacity_risk",
]
MAX_OBJECTIVE = 2**62
# CP-SAT work units, not seconds: a wall-clock limit gave different plans for the same input on a
# busy machine. The demo portfolio needs at most 0.25 units across the slider settings tried.
SOLVER_WORK_LIMIT = 2.0
PROBABILITY_SCALE = 10_000


class PriceOption(Contract):
    id: OptionId
    revenue_vnd: Money
    win_probability_bps: Probability


class Opportunity(Contract):
    id: BidId
    cost_vnd: Money
    bid_cost_vnd: Money = 0
    resource_demands: dict[ResourceKey, ResourceUnits] = Field(default_factory=dict)
    eligibility: EligibilityStatus = EligibilityStatus.UNKNOWN
    conflict_group: BidId | None = None
    options: list[PriceOption] = Field(min_length=1, max_length=5)

    @model_validator(mode="after")
    def check_options(self) -> Self:
        if len({option.id for option in self.options}) != len(self.options):
            raise ValueError("price option IDs must be unique within an opportunity")
        return self


class BackupCapacity(Contract):
    units: ResourceUnits
    cost_per_unit_vnd: Money


class OverbookingInput(Contract):
    opportunities: list[Opportunity] = Field(max_length=50)
    resource_limits: dict[ResourceKey, ResourceUnits]
    backup: dict[ResourceKey, BackupCapacity] = Field(default_factory=dict)
    alpha_bps: Probability = 500
    # 200 scenarios let the optimiser overfit: 18 of 40 seeds broke a 5% limit out of sample on
    # the seven-tender case in the tests; none of 15 seeds did at 1000.
    scenarios: Annotated[int, Field(strict=True, ge=1, le=2000)] = 1000
    seed: Annotated[int, Field(strict=True, ge=0, le=2**32 - 1)] = 0
    minimum_margin_bps: BasisPoints = 0
    overflow_penalty_vnd: Money = 0
    validation_scenarios: Annotated[int, Field(strict=True, ge=0, le=20_000)] = 5000
    # Safety stop only. SOLVER_WORK_LIMIT normally ends the search, so the plan is repeatable.
    time_limit_ms: Annotated[int, Field(strict=True, ge=100, le=10_000)] = 10_000

    @model_validator(mode="after")
    def check_references(self) -> Self:
        if len({item.id for item in self.opportunities}) != len(self.opportunities):
            raise ValueError("opportunity IDs must be unique")
        limits = self.resource_limits.keys()
        if any(not item.resource_demands.keys() <= limits for item in self.opportunities):
            raise ValueError("all resource demands require an explicit limit")
        if not self.backup.keys() <= limits:
            raise ValueError("backup capacity must refer to a limited resource key")
        return self


class ChosenBid(Contract):
    opportunity_id: BidId
    option_id: OptionId
    revenue_vnd: int
    win_probability_bps: int
    expected_profit_vnd: int


class ScenarioMetrics(Contract):
    scenarios: int
    seed: int
    expected_profit_vnd: int
    profit_p10_vnd: int
    profit_p50_vnd: int
    profit_p90_vnd: int
    expected_wins_milli: int
    overflow_scenarios: int
    overflow_probability_bps: int
    overflow_probability_by_key_bps: dict[ResourceKey, int]
    expected_backup_units_by_key: dict[ResourceKey, float]
    expected_backup_cost_vnd: int


class OverbookingDecision(Contract):
    status: SolverStatus
    selected: list[ChosenBid] = Field(default_factory=list)
    metrics: ScenarioMetrics | None = None
    validation: ScenarioMetrics | None = None
    max_overflow_scenarios: int
    distinct_scenarios: int
    floor_prices_vnd: dict[BidId, int]
    excluded: dict[BidId, ExclusionReason] = Field(default_factory=dict)
    reasons: list[str] = Field(default_factory=list)
    elapsed_ms: float


def sample_draws(
    opportunities: list[Opportunity], scenarios: int, seed: int, stream: str = "solve"
) -> list[list[int]]:
    """Return one integer draw in [0, 10000) per opportunity and scenario.

    Each opportunity has its own stream keyed by ``stream``, ``seed`` and its ID, so the
    validation draws are independent of the solve draws and adding or removing an
    opportunity leaves the others' scenarios unchanged (common random numbers for what-if). An
    option with probability ``p`` wins in scenario ``s`` exactly when ``draw < p``, so every
    price option of one opportunity is compared on the same draws.
    """
    streams = [Random(f"{stream}:{seed}:{item.id}") for item in opportunities]
    return [
        [int(rng.random() * PROBABILITY_SCALE) for rng in streams] for _ in range(scenarios)
    ]


def _percentile(values: list[int], tenths: int) -> int:
    ordered = sorted(values)
    return ordered[(len(ordered) * tenths + 9) // 10 - 1]


def _exclusion(
    item: Opportunity, floor: int
) -> tuple[list[PriceOption], ExclusionReason | None]:
    if item.eligibility != EligibilityStatus.PASS:
        return [], "eligibility_not_pass"
    viable = [opt for opt in item.options if opt.revenue_vnd and opt.revenue_vnd >= floor]
    return viable, None if viable else "minimum_margin"


def _evaluate(
    request: OverbookingInput,
    chosen: dict[BidId, PriceOption],
    draws: list[list[int]],
    seed: int,
) -> ScenarioMetrics:
    index = {item.id: position for position, item in enumerate(request.opportunities)}
    picked = [(item, chosen[item.id]) for item in request.opportunities if item.id in chosen]
    profits: list[int] = []
    wins = 0
    overflow_count = 0
    key_overflow: defaultdict[str, int] = defaultdict(int)
    backup_units: defaultdict[str, int] = defaultdict(int)
    backup_cost = 0
    for row in draws:
        load: defaultdict[str, int] = defaultdict(int)
        profit = -sum(item.bid_cost_vnd for item, _ in picked)
        for item, option in picked:
            if row[index[item.id]] < option.win_probability_bps:
                wins += 1
                profit += option.revenue_vnd - item.cost_vnd
                for key, units in item.resource_demands.items():
                    load[key] += units
        overflowed = False
        for key, used in load.items():
            excess = max(0, used - request.resource_limits[key])
            spare = request.backup.get(key)
            covered = min(excess, spare.units) if spare else 0
            if covered:
                backup_units[key] += covered
                backup_cost += covered * spare.cost_per_unit_vnd
                profit -= covered * spare.cost_per_unit_vnd
            if excess > covered:
                key_overflow[key] += 1
                overflowed = True
        if overflowed:
            overflow_count += 1
            profit -= request.overflow_penalty_vnd
        profits.append(profit)

    total = len(draws)
    return ScenarioMetrics(
        scenarios=total,
        seed=seed,
        expected_profit_vnd=sum(profits) // total,
        profit_p10_vnd=_percentile(profits, 1),
        profit_p50_vnd=_percentile(profits, 5),
        profit_p90_vnd=_percentile(profits, 9),
        expected_wins_milli=wins * 1000 // total,
        overflow_scenarios=overflow_count,
        overflow_probability_bps=overflow_count * PROBABILITY_SCALE // total,
        overflow_probability_by_key_bps={
            key: key_overflow[key] * PROBABILITY_SCALE // total for key in request.resource_limits
        },
        expected_backup_units_by_key={
            key: round(backup_units[key] / total, 3) for key in request.backup
        },
        expected_backup_cost_vnd=backup_cost // total,
    )


def evaluate_selection(
    request: OverbookingInput,
    chosen: dict[BidId, OptionId],
    *,
    seed: int | None = None,
    scenarios: int | None = None,
    stream: str = "solve",
) -> ScenarioMetrics:
    """Score a fixed choice on (optionally fresh) scenarios, e.g. for out-of-sample checks."""
    options = {item.id: {opt.id: opt for opt in item.options} for item in request.opportunities}
    if not all(opp in options and option in options[opp] for opp, option in chosen.items()):
        raise ValueError("chosen options must refer to known opportunities and options")
    seed = request.seed if seed is None else seed
    count = request.scenarios if scenarios is None else scenarios
    if not 1 <= count <= 10**5:
        raise ValueError("scenarios must be between 1 and 100000")
    draws = sample_draws(request.opportunities, count, seed, stream)
    picked = {opp: options[opp][option] for opp, option in chosen.items()}
    return _evaluate(request, picked, draws, seed)


class _Plan:
    """Scenario bookkeeping shared by the greedy warm start and the CP-SAT model."""

    def __init__(
        self,
        request: OverbookingInput,
        candidates: list[tuple[int, Opportunity, PriceOption, int]],
        patterns: list[tuple[tuple[bool, ...], int]],
        budget: int,
    ) -> None:
        self.request = request
        self.candidates = candidates
        self.patterns = patterns
        self.budget = budget
        self.demand_by_key: dict[str, list[tuple[int, int]]] = {
            key: [
                (index, item.resource_demands[key])
                for index, (_, item, _, _) in enumerate(candidates)
                if item.resource_demands.get(key, 0)
            ]
            for key in request.resource_limits
        }

    def ceiling(self, pattern: tuple[bool, ...], key: str) -> int:
        peak: defaultdict[str, int] = defaultdict(int)
        for index, units in self.demand_by_key[key]:
            if pattern[index]:
                item_id = self.candidates[index][1].id
                peak[item_id] = max(peak[item_id], units)
        return sum(peak.values())

    def loads(self, picks: set[int]) -> list[dict[str, int]]:
        return [
            {
                key: sum(units for index, units in rows if index in picks and pattern[index])
                for key, rows in self.demand_by_key.items()
            }
            for pattern, _ in self.patterns
        ]

    def overflowed(self, load: dict[str, int]) -> bool:
        limits, backup = self.request.resource_limits, self.request.backup
        return any(
            used > limits[key] + (backup[key].units if key in backup else 0)
            for key, used in load.items()
        )

    def _pattern_cost(self, load: dict[str, int]) -> tuple[int, bool]:
        cost = 0
        for key, spare in self.request.backup.items():
            cost += min(spare.units, max(0, load[key] - self.request.resource_limits[key])) * (
                spare.cost_per_unit_vnd
            )
        return cost, self.overflowed(load)

    def objective(self, picks: set[int]) -> int:
        """Sum over scenarios of profit for ``picks``; equals the CP-SAT objective."""
        value = sum(self.candidates[index][3] for index in picks)
        for load, (_, weight) in zip(self.loads(picks), self.patterns, strict=True):
            cost, overflow = self._pattern_cost(load)
            value -= weight * (cost + overflow * self.request.overflow_penalty_vnd)
        return value

    def greedy(self) -> set[int]:
        """Add options by standalone value while the overflow budget and profit allow it."""
        picks: set[int] = set()
        taken: set[str] = set()
        groups: set[str] = set()
        loads = self.loads(picks)
        state = [self._pattern_cost(load) for load in loads]
        spent = 0
        order = sorted(range(len(self.candidates)), key=lambda i: -self.candidates[i][3])
        for index in order:
            _, item, _, coefficient = self.candidates[index]
            if item.id in taken or (item.conflict_group or item.id) in groups:
                continue
            gain, extra, updates = coefficient, 0, []
            for number, (pattern, weight) in enumerate(self.patterns):
                if not pattern[index] or not item.resource_demands:
                    continue
                load = dict(loads[number])
                for key, units in item.resource_demands.items():
                    load[key] += units
                cost, overflow = self._pattern_cost(load)
                old_cost, old_overflow = state[number]
                gain -= weight * (cost - old_cost)
                gain -= weight * (overflow - old_overflow) * self.request.overflow_penalty_vnd
                extra += weight * (overflow - old_overflow)
                updates.append((number, load, (cost, overflow)))
            if gain <= 0 or spent + extra > self.budget:
                continue
            picks.add(index)
            taken.add(item.id)
            groups.add(item.conflict_group or item.id)
            spent += extra
            for number, load, pattern_state in updates:
                loads[number], state[number] = load, pattern_state
        return picks


def solve_overbooking(request: OverbookingInput) -> OverbookingDecision:
    started = perf_counter()
    items = request.opportunities
    total = request.scenarios
    budget = request.alpha_bps * total // PROBABILITY_SCALE
    floors = {item.id: floor_price(item.cost_vnd, request.minimum_margin_bps) for item in items}
    draws = sample_draws(items, total, request.seed)

    excluded: dict[BidId, ExclusionReason] = {}
    candidates: list[tuple[int, Opportunity, PriceOption, int]] = []
    for position, item in enumerate(items):
        viable, reason = _exclusion(item, floors[item.id])
        if reason is not None:
            excluded[item.id] = reason
            continue
        positive = False
        for option in viable:
            wins = sum(row[position] < option.win_probability_bps for row in draws)
            coefficient = wins * (option.revenue_vnd - item.cost_vnd) - total * item.bid_cost_vnd
            if coefficient > 0:
                positive = True
                candidates.append((position, item, option, coefficient))
        if not positive:
            excluded[item.id] = "non_positive_expected_profit"

    # Scenarios with the same win pattern over all candidate options behave identically.
    weights: dict[tuple[bool, ...], int] = defaultdict(int)
    for row in draws:
        weights[tuple(row[pos] < opt.win_probability_bps for pos, _, opt, _ in candidates)] += 1
    patterns = list(weights.items())
    plan = _Plan(request, candidates, patterns, budget)
    greedy = plan.greedy()

    model = cp_model.CpModel()
    x = [model.new_bool_var(f"x_{item.id}_{opt.id}") for _, item, opt, _ in candidates]
    for index, var in enumerate(x):
        model.add_hint(var, index in greedy)
    by_item: defaultdict[str, list[cp_model.IntVar]] = defaultdict(list)
    by_group: defaultdict[str, list[cp_model.IntVar]] = defaultdict(list)
    for var, (_, item, _, _) in zip(x, candidates, strict=True):
        by_item[item.id].append(var)
        if item.conflict_group is not None:
            by_group[item.conflict_group].append(var)
    for group in (*by_item.values(), *by_group.values()):
        if len(group) > 1:
            model.add_at_most_one(group)

    objective_vars: list[cp_model.IntVar] = list(x)
    objective_coefs = [coefficient for *_, coefficient in candidates]
    magnitude = sum(objective_coefs)
    overflow_vars: list[cp_model.IntVar] = []
    overflow_weights: list[int] = []
    hinted = plan.loads(greedy)
    for number, (pattern, weight) in enumerate(patterns):
        z: cp_model.IntVar | None = None
        for key, limit in request.resource_limits.items():
            terms = [(units, x[c]) for c, units in plan.demand_by_key[key] if pattern[c]]
            ceiling = plan.ceiling(pattern, key)
            if ceiling <= limit:
                continue
            load = cp_model.LinearExpr.weighted_sum(
                [var for _, var in terms], [units for units, _ in terms]
            )
            excess_hint = max(0, hinted[number][key] - limit)
            spare = request.backup.get(key)
            spare_units = spare.units if spare is not None else 0
            covered: cp_model.LinearExprT = 0
            if spare is not None and spare.units:
                excess = model.new_int_var(0, ceiling - limit, f"excess_{number}_{key}")
                model.add_max_equality(excess, [0, load - limit])
                used = model.new_int_var(0, spare.units, f"backup_{number}_{key}")
                model.add_min_equality(used, [spare.units, excess])
                model.add_hint(excess, excess_hint)
                model.add_hint(used, min(spare.units, excess_hint))
                covered = used
                objective_vars.append(used)
                objective_coefs.append(-weight * spare.cost_per_unit_vnd)
                magnitude += weight * spare.cost_per_unit_vnd * spare.units
            big_m = ceiling - limit - spare_units
            if big_m <= 0:
                continue
            if budget == 0:
                model.add(load - covered <= limit)
                continue
            if z is None:
                z = model.new_bool_var(f"overflow_{number}")
                model.add_hint(z, plan.overflowed(hinted[number]))
                overflow_vars.append(z)
                overflow_weights.append(weight)
                objective_vars.append(z)
                objective_coefs.append(-weight * request.overflow_penalty_vnd)
                magnitude += weight * request.overflow_penalty_vnd
            model.add(load - covered <= limit + big_m * z)
    if overflow_vars:
        model.add(cp_model.LinearExpr.weighted_sum(overflow_vars, overflow_weights) <= budget)

    result_fields = {
        "max_overflow_scenarios": budget,
        "distinct_scenarios": len(patterns),
        "floor_prices_vnd": floors,
    }
    if magnitude > MAX_OBJECTIVE:
        return OverbookingDecision(
            **result_fields,
            status="MODEL_INVALID",
            excluded=excluded,
            reasons=["objective_out_of_range"],
            elapsed_ms=round((perf_counter() - started) * 1000, 3),
        )

    model.maximize(cp_model.LinearExpr.weighted_sum(objective_vars, objective_coefs))
    solver = cp_model.CpSolver()
    solver.parameters.max_deterministic_time = SOLVER_WORK_LIMIT
    solver.parameters.max_time_in_seconds = request.time_limit_ms / 1000
    solver.parameters.num_workers = 1
    solver.parameters.random_seed = request.seed % 2**31
    status = solver.status_name(solver.solve(model))
    if status == "MODEL_INVALID":
        return OverbookingDecision(
            **result_fields,
            status=status,
            excluded=excluded,
            reasons=["solver_model_invalid"],
            elapsed_ms=round((perf_counter() - started) * 1000, 3),
        )
    reasons: list[str] = []
    picks = greedy
    if status in {"OPTIMAL", "FEASIBLE"}:
        found = {index for index, var in enumerate(x) if solver.value(var)}
        if status == "OPTIMAL" or plan.objective(found) >= plan.objective(greedy):
            picks = found
    else:
        # The greedy plan satisfies every constraint of the model, so it is a valid answer.
        status = "FEASIBLE"
        reasons.append("solver_time_limit_greedy_plan")

    chosen: dict[BidId, PriceOption] = {}
    selected: list[ChosenBid] = []
    for index, (_, item, option, coefficient) in enumerate(candidates):
        if index in picks:
            chosen[item.id] = option
            selected.append(
                ChosenBid(
                    opportunity_id=item.id,
                    option_id=option.id,
                    revenue_vnd=option.revenue_vnd,
                    win_probability_bps=option.win_probability_bps,
                    expected_profit_vnd=coefficient // total,
                )
            )
    for item in items:
        if item.id not in chosen and item.id not in excluded:
            excluded[item.id] = "capacity_risk"
    validation = None
    if not selected:
        reasons.append("no_bids_selected")
    if request.validation_scenarios:
        held_out = sample_draws(items, request.validation_scenarios, request.seed, "validation")
        validation = _evaluate(request, chosen, held_out, request.seed)
        if validation.overflow_probability_bps > request.alpha_bps:
            reasons.append("validation_overflow_above_alpha")
    return OverbookingDecision(
        **result_fields,
        status=status,
        selected=selected,
        metrics=_evaluate(request, chosen, draws, request.seed),
        validation=validation,
        excluded={item.id: excluded[item.id] for item in items if item.id in excluded},
        reasons=reasons,
        elapsed_ms=round((perf_counter() - started) * 1000, 3),
    )
