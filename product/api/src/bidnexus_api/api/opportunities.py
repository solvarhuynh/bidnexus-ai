"""Bid portfolio under win uncertainty, and restrictive-clause checks for uploaded tenders."""

from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from bidnexus_ai.restrictive import (
    PackageContext,
    RestrictiveFlag,
    detect_restrictive_clauses,
    draft_clarification_request,
)
from bidnexus_api.api.tenders import tender_record
from bidnexus_api.demo_data import FixtureRisk, load_fixture
from bidnexus_api.workspace_store import Workspace, workspace
from bidnexus_contracts.models import Contract, EligibilityStatus, TimeWindow
from bidnexus_decision.overbooking import (
    BackupCapacity,
    Opportunity,
    OverbookingInput,
    PriceOption,
    ScenarioMetrics,
    evaluate_selection,
    solve_overbooking,
)
from bidnexus_decision.portfolio import Bid, PortfolioInput, solve_portfolio
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field

router = APIRouter(prefix="/api/v1/demo/opportunities", tags=["Synthetic demo"])
workspace_router = APIRouter(
    prefix="/api/v1/demo/workspace/tenders", tags=["workspace-restrictive-clauses"]
)

SCENARIOS = 1000
VALIDATION_SCENARIOS = 5000


class RiskControls(Contract):
    staff_capacity: Annotated[int, Field(strict=True, ge=0, le=60)]
    alpha_bps: Annotated[int, Field(strict=True, ge=0, le=3000)] = 500
    backup_staff: Annotated[int, Field(strict=True, ge=0, le=20)] = 0
    win_shift_bps: Annotated[int, Field(strict=True, ge=-1500, le=1500)] = 0


class PricePoint(Contract):
    option_id: str
    price_ratio_bps: int
    price_vnd: int
    win_probability_bps: int
    expected_profit_vnd: int


class RiskTenderResult(Contract):
    id: str
    budget_vnd: int
    cost_vnd: int
    staff: int
    weeks: list[date]
    prices: list[PricePoint]
    cautious_option: str | None
    chosen_option: str | None
    excluded_reason: str | None


class WeekRisk(Contract):
    week: date
    cautious_overflow_bps: int
    chosen_overflow_bps: int


class RiskPlan(Contract):
    input: RiskControls
    synthetic: Literal[True] = True
    seed: int
    status: str
    cautious: ScenarioMetrics
    chosen: ScenarioMetrics
    within_limit: bool
    backup_cost_per_person_week_vnd: int
    overflow_penalty_vnd: int
    weeks: list[WeekRisk]
    tenders: list[RiskTenderResult]
    elapsed_ms: float


def _key(week: date) -> str:
    return f"anchor:{week.isoformat()}:staff"


def _opportunities(risk: FixtureRisk, shift_bps: int) -> list[Opportunity]:
    return [
        Opportunity(
            id=item.id,
            cost_vnd=item.cost_vnd,
            bid_cost_vnd=risk.bid_cost_vnd,
            resource_demands={_key(week): item.staff for week in item.weeks},
            eligibility=EligibilityStatus.PASS,
            options=[
                PriceOption(
                    id=price.id,
                    revenue_vnd=item.budget_vnd * price.price_ratio_bps // 10_000,
                    win_probability_bps=min(10_000, max(0, price.win_probability_bps + shift_bps)),
                )
                for price in risk.price_curve
            ],
        )
        for item in risk.tenders
    ]


def _expected_profit(item: Opportunity, option: PriceOption) -> int:
    margin = option.revenue_vnd - item.cost_vnd
    return margin * option.win_probability_bps // 10_000 - item.bid_cost_vnd


def _cautious_choice(items: list[Opportunity], limits: dict[str, int]) -> dict[str, str]:
    """Best expected profit when every submitted bid must fit as if all of them were won."""
    start = datetime(2027, 1, 1, tzinfo=UTC)
    window = TimeWindow(start=start, end=start + timedelta(days=1))
    bids = []
    refs: dict[str, tuple[str, str]] = {}
    for item in items:
        for option in item.options:
            expected = _expected_profit(item, option)
            if expected <= 0:
                continue
            bid_id = f"{item.id}:{option.id}"
            refs[bid_id] = (item.id, option.id)
            bids.append(
                Bid(
                    id=bid_id,
                    revenue_vnd=item.cost_vnd + expected,
                    cost_vnd=item.cost_vnd,
                    staff=0,
                    window=window,
                    eligibility=item.eligibility,
                    conflict_group=item.id,
                    resource_demands=item.resource_demands,
                )
            )
    result = solve_portfolio(PortfolioInput(bids=bids, staff_capacity=0, resource_limits=limits))
    return dict(refs[bid_id] for bid_id in result.selected)


@router.get("/defaults")
def defaults() -> RiskControls:
    return RiskControls(staff_capacity=load_fixture().risk.staff_capacity)


@router.post("/plan")
def plan(controls: RiskControls) -> RiskPlan:
    """Compare "submit only what fits if everything is won" with a risk-limited portfolio."""
    fixture = load_fixture()
    risk = fixture.risk
    seed = fixture.provenance.seed or 0
    items = _opportunities(risk, controls.win_shift_bps)
    limits = {_key(week): controls.staff_capacity for week in risk.weeks}
    backup = {
        key: BackupCapacity(
            units=controls.backup_staff, cost_per_unit_vnd=risk.backup_cost_per_person_week_vnd
        )
        for key in limits
        if controls.backup_staff
    }
    request = OverbookingInput(
        opportunities=items,
        resource_limits=limits,
        backup=backup,
        alpha_bps=controls.alpha_bps,
        scenarios=SCENARIOS,
        seed=seed,
        overflow_penalty_vnd=risk.overflow_penalty_vnd,
        validation_scenarios=VALIDATION_SCENARIOS,
    )
    decision = solve_overbooking(request)
    if decision.validation is None:
        raise HTTPException(500, "RISK_VALIDATION_MISSING")
    chosen = {row.opportunity_id: row.option_id for row in decision.selected}
    cautious = _cautious_choice(items, limits)
    # Both plans are scored on the same held-out draws, never on the ones used to optimise.
    cautious_metrics = evaluate_selection(
        request, cautious, scenarios=VALIDATION_SCENARIOS, stream="validation"
    )
    return RiskPlan(
        input=controls,
        seed=seed,
        status=decision.status,
        cautious=cautious_metrics,
        chosen=decision.validation,
        within_limit=decision.validation.overflow_probability_bps <= controls.alpha_bps,
        backup_cost_per_person_week_vnd=risk.backup_cost_per_person_week_vnd,
        overflow_penalty_vnd=risk.overflow_penalty_vnd,
        weeks=[
            WeekRisk(
                week=week,
                cautious_overflow_bps=cautious_metrics.overflow_probability_by_key_bps[_key(week)],
                chosen_overflow_bps=decision.validation.overflow_probability_by_key_bps[_key(week)],
            )
            for week in risk.weeks
        ],
        tenders=[
            RiskTenderResult(
                id=source.id,
                budget_vnd=source.budget_vnd,
                cost_vnd=source.cost_vnd,
                staff=source.staff,
                weeks=source.weeks,
                prices=[
                    PricePoint(
                        option_id=option.id,
                        price_ratio_bps=price.price_ratio_bps,
                        price_vnd=option.revenue_vnd,
                        win_probability_bps=option.win_probability_bps,
                        expected_profit_vnd=_expected_profit(item, option),
                    )
                    for option, price in zip(item.options, risk.price_curve, strict=True)
                ],
                cautious_option=cautious.get(source.id),
                chosen_option=chosen.get(source.id),
                excluded_reason=decision.excluded.get(source.id),
            )
            for source, item in zip(risk.tenders, items, strict=True)
        ],
        elapsed_ms=decision.elapsed_ms,
    )


class RestrictiveCheck(Contract):
    flags: list[RestrictiveFlag]
    checked_requirements: int
    draft: str | None


@workspace_router.post("/{tender_id}/restrictive-check")
def restrictive_check(
    store: Annotated[Workspace, Depends(workspace)], tender_id: UUID, context: PackageContext
) -> RestrictiveCheck:
    """Flag clauses for a human to read. Nothing is stored and nothing is sent anywhere."""
    record = tender_record(store, tender_id)
    if record.needs_ocr:
        raise HTTPException(409, "RESTRICTIVE_CHECK_NEEDS_TEXT")
    flags = detect_restrictive_clauses(record.requirements, context)
    return RestrictiveCheck(
        flags=flags,
        checked_requirements=len(record.requirements),
        draft=draft_clarification_request(flags, package_name=record.title) if flags else None,
    )
