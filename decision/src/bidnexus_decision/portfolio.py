from collections import defaultdict
from time import perf_counter
from typing import Annotated, Literal, Self

from bidnexus_contracts.models import BasisPoints, Contract, EligibilityStatus, TimeWindow
from ortools.sat.python import cp_model
from pydantic import Field, model_validator

BidId = Annotated[str, Field(min_length=1, max_length=80)]
Money = Annotated[int, Field(strict=True, ge=0, le=10**14)]
ResourceUnits = Annotated[int, Field(strict=True, ge=0, le=10**7)]
ResourceKey = Annotated[str, Field(min_length=1, max_length=140)]
SolverStatus = Literal["OPTIMAL", "FEASIBLE", "INFEASIBLE", "UNKNOWN", "MODEL_INVALID"]


class Bid(Contract):
    id: BidId
    revenue_vnd: Money
    cost_vnd: Money
    staff: ResourceUnits
    window: TimeWindow
    equipment: ResourceUnits = 0
    eligibility: EligibilityStatus = EligibilityStatus.UNKNOWN
    conflict_group: BidId | None = None
    resource_demands: dict[ResourceKey, ResourceUnits] = Field(default_factory=dict)


class PortfolioInput(Contract):
    bids: list[Bid] = Field(max_length=50)
    staff_capacity: ResourceUnits
    equipment_capacity: ResourceUnits = 0
    budget_vnd: Money | None = None
    minimum_margin_bps: BasisPoints = 0
    forced_ids: list[BidId] = Field(default_factory=list, max_length=50)
    excluded_ids: list[BidId] = Field(default_factory=list, max_length=50)
    resource_limits: dict[ResourceKey, ResourceUnits] = Field(default_factory=dict)
    forced_groups: list[BidId] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def check_bid_ids(self) -> Self:
        ids = {bid.id for bid in self.bids}
        if len(ids) != len(self.bids):
            raise ValueError("bid IDs must be unique")
        if not set(self.forced_ids + self.excluded_ids) <= ids:
            raise ValueError("forced and excluded IDs must refer to bids")
        if any(not bid.resource_demands.keys() <= self.resource_limits.keys() for bid in self.bids):
            raise ValueError("all resource demands require an explicit limit")
        return self


class ConstraintDiagnostic(Contract):
    code: str
    bid_ids: list[BidId]
    required: int | None = None
    available: int | None = None
    resource_key: ResourceKey | None = Field(default=None, exclude_if=lambda value: value is None)


class PortfolioDecision(Contract):
    status: SolverStatus
    selected: list[BidId] = Field(default_factory=list)
    profit_vnd: int | None = None
    revenue_vnd: int | None = None
    cost_vnd: int | None = None
    peak_staff: int | None = None
    peak_equipment: int | None = None
    margin_bps: int | None = None
    floor_prices_vnd: dict[BidId, int]
    reasons: list[str] = Field(default_factory=list)
    diagnostics: list[ConstraintDiagnostic] = Field(default_factory=list)
    elapsed_ms: float


def floor_price(cost_vnd: int, minimum_margin_bps: int) -> int:
    """Round the internal price floor up to one VND without floating point."""
    if type(cost_vnd) is not int or cost_vnd < 0:
        raise ValueError("cost_vnd must be a nonnegative integer")
    if type(minimum_margin_bps) is not int or not 0 <= minimum_margin_bps < 10_000:
        raise ValueError("minimum_margin_bps must be between 0 and 9999")
    denominator = 10_000 - minimum_margin_bps
    return (cost_vnd * 10_000 + denominator - 1) // denominator


def _overlaps(bids: list[Bid]) -> list[list[Bid]]:
    starts = sorted({bid.window.start for bid in bids})
    return [[bid for bid in bids if bid.window.start <= start < bid.window.end] for start in starts]


def _conflicts(bids: list[Bid]) -> list[list[Bid]]:
    groups: defaultdict[BidId, list[Bid]] = defaultdict(list)
    for bid in bids:
        if bid.conflict_group is not None:
            groups[bid.conflict_group].append(bid)
    return list(groups.values())


def _blocked(bid: Bid, excluded: set[BidId], floor: int) -> str | None:
    if bid.id in excluded:
        return "excluded_bid"
    if bid.eligibility != EligibilityStatus.PASS:
        return "eligibility_not_pass"
    if bid.revenue_vnd == 0 or bid.revenue_vnd < floor:
        return "minimum_margin"
    return None


def _peak(groups: list[list[Bid]], field: Literal["staff", "equipment"]) -> list[Bid]:
    return max(groups, key=lambda group: sum(getattr(bid, field) for bid in group), default=[])


def _forced_diagnostics(
    request: PortfolioInput,
    forced_bids: list[Bid],
    blocked: dict[BidId, str],
) -> list[ConstraintDiagnostic]:
    diagnostics = [
        ConstraintDiagnostic(code=blocked[bid.id], bid_ids=[bid.id])
        for bid in forced_bids
        if bid.id in blocked
    ]
    overlaps = _overlaps(forced_bids)
    for field, available in (
        ("staff", request.staff_capacity),
        ("equipment", request.equipment_capacity),
    ):
        group = _peak(overlaps, field)
        needed = sum(getattr(bid, field) for bid in group)
        if needed > available:
            diagnostics.append(
                ConstraintDiagnostic(
                    code=f"{field}_capacity",
                    bid_ids=[bid.id for bid in group],
                    required=needed,
                    available=available,
                )
            )

    cost = sum(bid.cost_vnd for bid in forced_bids)
    if request.budget_vnd is not None and cost > request.budget_vnd:
        diagnostics.append(
            ConstraintDiagnostic(
                code="budget_capacity",
                bid_ids=[bid.id for bid in forced_bids],
                required=cost,
                available=request.budget_vnd,
            )
        )
    diagnostics.extend(
        ConstraintDiagnostic(code="bid_conflict", bid_ids=[bid.id for bid in group])
        for group in _conflicts(forced_bids)
        if len(group) > 1
    )
    for key, available in request.resource_limits.items():
        group = [bid for bid in forced_bids if bid.resource_demands.get(key, 0)]
        needed = sum(bid.resource_demands[key] for bid in group)
        if needed > available:
            diagnostics.append(
                ConstraintDiagnostic(
                    code="period_capacity",
                    bid_ids=[bid.id for bid in group],
                    required=needed,
                    available=available,
                    resource_key=key,
                )
            )
    return diagnostics


def solve_portfolio(request: PortfolioInput) -> PortfolioDecision:
    started = perf_counter()
    bids = request.bids
    floors = {bid.id: floor_price(bid.cost_vnd, request.minimum_margin_bps) for bid in bids}
    forced = set(request.forced_ids)
    excluded = set(request.excluded_ids)
    blocked: dict[BidId, str] = {}

    model = cp_model.CpModel()
    choice = {bid.id: model.new_bool_var(bid.id) for bid in bids}
    demand_by_key: defaultdict[ResourceKey, list[cp_model.LinearExpr]] = defaultdict(list)
    bids_by_group: defaultdict[BidId, list[Bid]] = defaultdict(list)
    for bid in bids:
        reason = _blocked(bid, excluded, floors[bid.id])
        if reason is not None:
            blocked[bid.id] = reason
            model.add(choice[bid.id] == 0)
        if bid.id in forced:
            model.add(choice[bid.id] == 1)
        if bid.conflict_group is not None:
            bids_by_group[bid.conflict_group].append(bid)
        for key, units in bid.resource_demands.items():
            if units:
                demand_by_key[key].append(units * choice[bid.id])

    for group in _overlaps(bids):
        model.add(sum(bid.staff * choice[bid.id] for bid in group) <= request.staff_capacity)
        model.add(
            sum(bid.equipment * choice[bid.id] for bid in group) <= request.equipment_capacity
        )
    for group in bids_by_group.values():
        model.add_at_most_one(choice[bid.id] for bid in group)
    for key, terms in demand_by_key.items():
        model.add(sum(terms) <= request.resource_limits[key])
    available_to_force = {
        group: [bid for bid in bids_by_group[group] if bid.id not in blocked]
        for group in request.forced_groups
    }
    for group in available_to_force.values():
        model.add_exactly_one(choice[bid.id] for bid in group)
    if request.budget_vnd is not None:
        model.add(sum(bid.cost_vnd * choice[bid.id] for bid in bids) <= request.budget_vnd)

    model.maximize(sum((bid.revenue_vnd - bid.cost_vnd) * choice[bid.id] for bid in bids))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 1.0
    solver.parameters.num_workers = 1
    result = solver.solve(model)
    status = solver.status_name(result)
    result_fields = {
        "status": status,
        "floor_prices_vnd": floors,
        "elapsed_ms": round((perf_counter() - started) * 1000, 3),
    }

    if status == "INFEASIBLE":
        implied = {group[0].id for group in available_to_force.values() if len(group) == 1}
        forced_bids = [bid for bid in bids if bid.id in forced | implied]
        diagnostics = _forced_diagnostics(request, forced_bids, blocked)
        diagnostics.extend(
            ConstraintDiagnostic(
                code="forced_group_unavailable",
                bid_ids=[group_id],
            )
            for group_id, group in available_to_force.items()
            if not group
        )
        reasons = sorted({item.code for item in diagnostics}) or ["hard_constraints"]
        return PortfolioDecision(**result_fields, reasons=reasons, diagnostics=diagnostics)
    if status not in {"OPTIMAL", "FEASIBLE"}:
        return PortfolioDecision(**result_fields)

    selected = [bid for bid in bids if solver.value(choice[bid.id])]
    revenue = sum(bid.revenue_vnd for bid in selected)
    cost = sum(bid.cost_vnd for bid in selected)
    groups = _overlaps(selected)
    return PortfolioDecision(
        **result_fields,
        selected=[bid.id for bid in selected],
        profit_vnd=revenue - cost,
        revenue_vnd=revenue,
        cost_vnd=cost,
        peak_staff=sum(bid.staff for bid in _peak(groups, "staff")),
        peak_equipment=sum(bid.equipment for bid in _peak(groups, "equipment")),
        margin_bps=(revenue - cost) * 10_000 // revenue if revenue else None,
        reasons=["no_bids_selected"] if not selected else [],
    )
