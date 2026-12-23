from datetime import UTC, datetime
from itertools import combinations
from time import perf_counter
from typing import Annotated, Self
from uuid import UUID, uuid4

from bidnexus_contracts.models import BasisPoints, Contract, EligibilityStatus, VerificationStatus
from bidnexus_decision.consortium import (
    Capability,
    Company,
    ConsortiumDecision,
    ConsortiumInput,
    MemberEvaluation,
    PartnerConsent,
    Rule,
    evaluate_members,
    search_consortia,
)
from bidnexus_decision.fair_share import shapley_vnd
from bidnexus_decision.portfolio import Bid, PortfolioDecision, PortfolioInput, solve_portfolio
from bidnexus_decision.simulation import OperationEstimate, SimulationInput, simulate
from pydantic import Field, model_validator

from bidnexus_api.demo_data import DemoBidId, DemoFixture, DemoPartnerId

Units = Annotated[int, Field(strict=True, ge=0, le=100_000)]
Budget = Annotated[int, Field(strict=True, ge=0, le=10**12)]
CostDelta = Annotated[int, Field(strict=True, ge=-(10**9), le=10**9)]


class ScenarioControls(Contract):
    staff_capacity: Units
    equipment_capacity: Units
    budget_vnd: Budget | None = None
    workload_bps: Annotated[int, Field(strict=True, ge=1000, le=20_000)] = 10_000
    minimum_margin_bps: BasisPoints = 0
    cost_deltas_vnd: dict[DemoBidId, CostDelta] = Field(default_factory=dict, max_length=3)
    forced_ids: list[DemoBidId] = Field(default_factory=list, max_length=3)
    locked_ids: list[DemoBidId] = Field(default_factory=list, max_length=3)
    withdrawn_ids: list[DemoPartnerId] = Field(default_factory=list, max_length=2)

    @model_validator(mode="after")
    def check_controls(self) -> Self:
        for values in (self.forced_ids, self.locked_ids, self.withdrawn_ids):
            if len(values) != len(set(values)):
                raise ValueError("Duplicate IDs are not allowed")
        if set(self.forced_ids).intersection(self.locked_ids):
            raise ValueError("The same bid cannot be locked and forced")
        return self


class FairShare(Contract):
    candidates_vnd: dict[str, int]
    selected_vnd: dict[str, int]
    selected_members: list[str]
    coalition_profit_vnd: int


class SimulationComparison(Contract):
    baseline: OperationEstimate | None
    scenario: OperationEstimate | None


class ScenarioResult(Contract):
    scenario_id: UUID
    calculated_at: datetime
    dataset_version: int
    input: ScenarioControls
    baseline: PortfolioDecision
    scenario: PortfolioDecision
    consortium_baseline: ConsortiumDecision
    consortium: ConsortiumDecision
    consortium_pairs: list[MemberEvaluation]
    fair_share: FairShare
    simulation: SimulationComparison
    changes: list[str]
    elapsed_ms: float


def default_controls(fixture: DemoFixture) -> ScenarioControls:
    return ScenarioControls(staff_capacity=fixture.portfolio.capacity.amount, equipment_capacity=6)


def _scale(amount: int, bps: int) -> int:
    return (amount * bps + 9999) // 10_000


def demo_bids(fixture: DemoFixture, controls: ScenarioControls) -> list[Bid]:
    equipment = {"A": 3, "B": 2, "C": 2}
    return [
        Bid(
            id=entry.id,
            revenue_vnd=entry.revenue_vnd,
            cost_vnd=entry.cost_vnd + controls.cost_deltas_vnd.get(entry.id, 0),
            staff=_scale(entry.staff, controls.workload_bps),
            equipment=_scale(equipment[entry.id], controls.workload_bps),
            window=fixture.portfolio.capacity.window,
            eligibility=EligibilityStatus.PASS,
        )
        for entry in fixture.portfolio.bids
    ]


def _portfolio(controls: ScenarioControls, bids: list[Bid], locked_in=()) -> PortfolioInput:
    return PortfolioInput(
        bids=bids,
        staff_capacity=controls.staff_capacity,
        equipment_capacity=controls.equipment_capacity,
        budget_vnd=controls.budget_vnd,
        minimum_margin_bps=controls.minimum_margin_bps,
        forced_ids=sorted(set(controls.forced_ids) | set(locked_in)),
        excluded_ids=sorted(set(controls.locked_ids) - set(locked_in)),
    )


def _consortium(fixture: DemoFixture, controls: ScenarioControls) -> ConsortiumInput:
    window = fixture.portfolio.capacity.window
    recipient = "synthetic-X"
    requirements = [
        ("staff", "person", fixture.consortium.requirements.minimum_staff),
        (
            "similar_contracts",
            "contract",
            fixture.consortium.requirements.minimum_similar_contracts,
        ),
    ]
    rule_inputs = [
        Rule(
            id=f"D-{key}",
            key=key,
            unit=unit,
            minimum=minimum,
            scope="AGGREGATE",
            verification_status=VerificationStatus.VERIFIED,
            evidence_ids=[f"synthetic-D:{key}"],
        )
        for key, unit, minimum in requirements
    ]
    companies = [
        Company(
            id=company.id,
            capabilities=[
                Capability(
                    key=key,
                    amount=getattr(company, key),
                    unit=unit,
                    window=window,
                    verification_status=VerificationStatus.VERIFIED,
                    evidence_ids=[f"synthetic-{company.id}:{key}"],
                )
                for key, unit, _ in requirements
            ],
            consent=(
                PartnerConsent(
                    recipient=recipient, shared_fields=["staff", "similar_contracts"], window=window
                )
                if company.id != "X"
                else None
            ),
        )
        for company in fixture.consortium.companies
    ]
    return ConsortiumInput(
        anchor_id="X",
        companies=companies,
        rules=rule_inputs,
        window=window,
        evaluated_at=window.start,
        recipient=recipient,
        withdrawn_ids=controls.withdrawn_ids,
    )


def _shares(
    request: ConsortiumInput, options: ConsortiumDecision, coalition_profit: int
) -> FairShare:
    candidates = sorted(
        company.id for company in request.companies if company.id not in request.withdrawn_ids
    )
    values = {frozenset(): 0}
    for count in range(1, len(candidates) + 1):
        for members in combinations(candidates, count):
            status = evaluate_members(request, list(members)).status
            values[frozenset(members)] = coalition_profit if status == EligibilityStatus.PASS else 0
    selected = list(options.options[0].member_ids) if options.options else []
    actual_values = {
        members: value for members, value in values.items() if members <= set(selected)
    }
    return FairShare(
        candidates_vnd=shapley_vnd(candidates, values),
        selected_members=selected,
        selected_vnd=shapley_vnd(selected, actual_values) if selected else {},
        coalition_profit_vnd=coalition_profit,
    )


def _operation(
    fixture: DemoFixture,
    controls: ScenarioControls,
    portfolio: PortfolioDecision,
) -> OperationEstimate | None:
    if (
        portfolio.cost_vnd is None
        or portfolio.peak_staff is None
        or portfolio.peak_equipment is None
    ):
        return None
    workload = sum(
        _scale(bid.staff * 40, controls.workload_bps)
        for bid in fixture.portfolio.bids
        if bid.id in portfolio.selected
    )
    return simulate(
        SimulationInput(
            workload_units=workload,
            staff=portfolio.peak_staff,
            equipment=portfolio.peak_equipment,
            unit_capacity_per_person_hour=1,
            unit_capacity_per_equipment_hour=3,
            sla_hours=40,
            base_cost_vnd=portfolio.cost_vnd,
            cost_per_workload_unit_vnd=0,
            shortage_penalty_per_unit_vnd=50_000,
            seed=fixture.provenance.seed or 0,
            cost_variation_bps=500,
            samples=128,
        )
    )


def recalculate(fixture: DemoFixture, controls: ScenarioControls) -> ScenarioResult:
    started = perf_counter()
    defaults = default_controls(fixture)
    baseline = solve_portfolio(_portfolio(defaults, demo_bids(fixture, defaults)))
    locked_in = set(baseline.selected).intersection(controls.locked_ids)
    scenario = solve_portfolio(_portfolio(controls, demo_bids(fixture, controls), locked_in))
    consortium_input = _consortium(fixture, controls)
    consortium = search_consortia(consortium_input)
    changes = []
    for bid_id, delta in sorted(controls.cost_deltas_vnd.items()):
        if delta:
            changes.append(f"Chi phí gói {bid_id} thay đổi {delta:+,} VND.")
    for key, label in (
        ("staff_capacity", "Giới hạn nhân sự"),
        ("equipment_capacity", "Giới hạn thiết bị"),
        ("workload_bps", "Khối lượng công việc"),
        ("minimum_margin_bps", "Biên lợi nhuận tối thiểu"),
        ("budget_vnd", "Ngân sách"),
    ):
        if getattr(defaults, key) != getattr(controls, key):
            changes.append(f"{label} đã thay đổi.")
    if controls.locked_ids:
        changes.append(f"Giữ trạng thái cơ sở của gói {', '.join(controls.locked_ids)}.")
    if controls.forced_ids:
        changes.append(f"Yêu cầu chọn gói {', '.join(controls.forced_ids)}.")
    if controls.withdrawn_ids:
        changes.append(f"Đã loại khỏi tập ứng viên: {', '.join(controls.withdrawn_ids)}.")
    if baseline.selected != scenario.selected and scenario.profit_vnd is not None:
        selection = ", ".join(scenario.selected) or "danh mục rỗng"
        changes.append(f"Bộ giải chọn {selection} theo các ràng buộc mới.")
    return ScenarioResult(
        scenario_id=uuid4(),
        calculated_at=datetime.now(UTC),
        dataset_version=fixture.schema_version,
        input=controls,
        baseline=baseline,
        scenario=scenario,
        consortium_baseline=search_consortia(_consortium(fixture, defaults)),
        consortium=consortium,
        consortium_pairs=[
            evaluate_members(consortium_input, list(pair))
            for pair in combinations(
                sorted(company.id for company in consortium_input.companies), 2
            )
        ],
        fair_share=_shares(consortium_input, consortium, fixture.consortium.profit_if_feasible_vnd),
        simulation=SimulationComparison(
            baseline=_operation(fixture, defaults, baseline),
            scenario=_operation(fixture, controls, scenario),
        ),
        changes=changes,
        elapsed_ms=round((perf_counter() - started) * 1000, 3),
    )
