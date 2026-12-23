from collections import defaultdict
from datetime import UTC, datetime
from itertools import combinations

from bidnexus_contracts.models import TimeWindow, VerificationStatus
from bidnexus_contracts.requirements import VerifiedRequirement
from bidnexus_decision.consortium import PartnerConsent
from bidnexus_decision.operations import (
    CompanyInput,
    ConsortiumOption,
    ContractAllocation,
    DecisionInput,
    TenderAssumptions,
    TenderRequirements,
    WeekCapacity,
    WorkShare,
    calculate_decision,
)

WEEK = datetime(2027, 1, 4, tzinfo=UTC).date()


def requirement(
    tender_id: str,
    *,
    threshold: int = 6,
    verified: bool = True,
) -> VerifiedRequirement:
    return VerifiedRequirement(
        requirement_id=f"{tender_id}-staff",
        tender_id=tender_id,
        document_id=f"{tender_id}-pdf",
        document_version=1,
        page_number=2,
        evidence_text=f"provide at least {threshold} staff",
        requirement_type="personnel",
        operator="gte",
        threshold=threshold,
        unit="person",
        applicability="AGGREGATE",
        verification_status=(
            VerificationStatus.VERIFIED if verified else VerificationStatus.UNVERIFIED
        ),
        verified_by="reviewer" if verified else None,
        verified_at=datetime.now(UTC) if verified else None,
    )


def company(company_id: str, staff: int, equipment: int = 4) -> CompanyInput:
    return CompanyInput(
        id=company_id,
        weeks=[WeekCapacity(week=WEEK, staff=staff, equipment=equipment)],
        labor_rate_vnd=100,
        equipment_rate_vnd=10,
        material_rate_vnd=1,
    )


def tender(tender_id: str, workload: int = 240) -> TenderAssumptions:
    return TenderAssumptions(
        tender_id=tender_id,
        start_week=WEEK,
        weeks=1,
        workload_units=workload,
        revenue_vnd=100_000,
        hours_per_week=40,
        units_per_person_hour=1,
        units_per_equipment_hour=3,
    )


def source(tender_id: str, req: VerifiedRequirement) -> TenderRequirements:
    return TenderRequirements(
        tender_id=tender_id,
        title=f"Tender {tender_id}",
        review_complete=True,
        needs_ocr=False,
        requirements=[req],
    )


def test_document_threshold_and_weekly_capacity_drive_eligibility() -> None:
    inputs = DecisionInput(anchor_id="X", companies=[company("X", 8)], tenders=[tender("A")])
    first = calculate_decision(inputs, [source("A", requirement("A", threshold=6))])
    second = calculate_decision(inputs, [source("A", requirement("A", threshold=9))])
    assert first.tenders[0].alternatives[0].eligibility == "PASS"
    assert second.tenders[0].alternatives[0].eligibility == "FAIL"
    assert "minimum_not_met" in second.tenders[0].alternatives[0].reasons

    shortage = DecisionInput(
        anchor_id="X",
        companies=[
            CompanyInput(
                id="X",
                weeks=[
                    WeekCapacity(week=WEEK, staff=20, equipment=4),
                    WeekCapacity(week=WEEK.replace(day=11), staff=20, equipment=4),
                ],
                commitments=[
                    ContractAllocation(
                        week=WEEK.replace(day=11), staff=14, equipment=0, contract_id="existing"
                    )
                ],
                labor_rate_vnd=100,
                equipment_rate_vnd=10,
                material_rate_vnd=1,
            )
        ],
        tenders=[
            TenderAssumptions(
                tender_id="A",
                start_week=WEEK,
                weeks=2,
                workload_units=640,
                revenue_vnd=100_000,
                hours_per_week=40,
                units_per_person_hour=1,
                units_per_equipment_hour=3,
            )
        ],
    )
    result = calculate_decision(shortage, [source("A", requirement("A", threshold=1))])
    row = result.tenders[0].alternatives[0].weeks[1]
    assert row.available_staff == 6
    assert row.staff_shortage == 2
    assert row.conflicts == ["existing"]
    assert "weekly_capacity_shortage" in result.tenders[0].alternatives[0].reasons


def test_workload_changes_cost_floor_and_profit() -> None:
    priced = company("X", 8).model_copy(
        update={
            "labor_rate_vnd": 1_000_000,
            "equipment_rate_vnd": 250_000,
            "material_rate_vnd": 125_000,
            "fixed_overhead_vnd": 25_000_000,
        }
    )
    base = DecisionInput(
        anchor_id="X",
        companies=[priced],
        tenders=[
            tender("A").model_copy(update={"revenue_vnd": 415_000_000}),
            tender("B").model_copy(update={"revenue_vnd": 450_000_000}),
        ],
        minimum_margin_bps=1000,
    )
    stress = base.model_copy(deep=True)
    stress.tenders[1].workload_units = 300
    sources = [source(key, requirement(key, threshold=1)) for key in ("A", "B")]
    before, after = [calculate_decision(inputs, sources) for inputs in (base, stress)]
    first = before.tenders[1].alternatives[0]
    second = after.tenders[1].alternatives[0]
    assert (first.weeks[0].required_staff, second.weeks[0].required_staff) == (6, 8)
    assert (first.weeks[0].required_equipment, second.weeks[0].required_equipment) == (2, 3)
    assert (first.cost_vnd, second.cost_vnd) == (315_000_000, 396_500_000)
    assert (first.floor_price_vnd, second.floor_price_vnd) == (350_000_000, 440_555_556)
    assert (first.profit_vnd, second.profit_vnd) == (135_000_000, 53_500_000)
    assert before.selected == ["B:independent"]
    assert after.selected == ["A:independent"]


def test_unknown_requirement_is_not_selectable_and_forced_is_infeasible() -> None:
    inputs = DecisionInput(anchor_id="X", companies=[company("X", 8)], tenders=[tender("A")])
    unknown = calculate_decision(inputs, [source("A", requirement("A", verified=False))])
    assert unknown.tenders[0].eligibility == "UNKNOWN"
    assert unknown.selected_tender_ids == []

    forced = inputs.model_copy(update={"forced_ids": ["A"]})
    result = calculate_decision(forced, [source("A", requirement("A", verified=False))])
    assert result.status == "INFEASIBLE"


def test_alternatives_are_one_tender_and_partner_withdrawal_recalculates() -> None:
    consent = PartnerConsent(
        recipient="X",
        purpose="consortium",
        shared_fields=["staff", "equipment", "cost", "work_share"],
        window=TimeWindow(
            start=datetime(2026, 1, 1, tzinfo=UTC),
            end=datetime(2028, 1, 1, tzinfo=UTC),
        ),
    )
    consortium_options = [
        ConsortiumOption(
            id=f"X{partner}",
            members=[
                WorkShare(company_id="X", workload_bps=5000, revenue_bps=anchor_share),
                WorkShare(company_id=partner, workload_bps=5000, revenue_bps=10_000 - anchor_share),
            ],
        )
        for partner, anchor_share in (("Y", 6000), ("Z", 5500))
    ]
    inputs = DecisionInput(
        anchor_id="X",
        companies=[
            company("X", 8),
            company("Y", 10).model_copy(update={"consent": consent}),
            company("Z", 9).model_copy(update={"consent": consent}),
        ],
        tenders=[
            tender("A", 120),
            tender("B", 80),
            tender("C", 160),
            tender("D", 320).model_copy(
                update={
                    "consortia": consortium_options,
                    "revenue_vnd": 220_000,
                }
            ),
        ],
    )
    sources = [
        source(key, requirement(key, threshold=threshold))
        for key, threshold in (("A", 1), ("B", 1), ("C", 1), ("D", 13))
    ]
    at = datetime(2027, 1, 1, tzinfo=UTC)
    current = calculate_decision(inputs, sources, evaluated_at=at)
    withdrawn = calculate_decision(
        inputs.model_copy(update={"withdrawn_ids": ["Y"]}),
        sources,
        evaluated_at=at,
    )
    assert current.tenders[3].alternatives[0].eligibility == "FAIL"
    assert [item.eligibility for item in current.tenders[3].alternatives[1:]] == ["PASS", "PASS"]
    assert "D:XY" in current.selected and len(current.selected) == 2
    assert "D:XZ" in withdrawn.selected and len(withdrawn.selected) == 2
    assert withdrawn.tenders[3].alternatives[1].reasons == ["member_withdrawn"]
    assert withdrawn.profit_vnd < current.profit_vnd

    for decision in (current, withdrawn):
        limits = {
            (row.company_id, row.week): (row.available_staff, row.available_equipment)
            for row in decision.capacity
        }
        candidates = [
            (item.tender_id, option)
            for item in decision.tenders
            for option in item.alternatives
            if option.eligibility == "PASS"
        ]
        objectives = []
        for count in range(len(candidates) + 1):
            for picked in combinations(candidates, count):
                if len({key for key, _ in picked}) != len(picked):
                    continue
                demand = defaultdict(lambda: [0, 0])
                for _, option in picked:
                    for row in option.weeks:
                        demand[row.company_id, row.week][0] += row.required_staff
                        demand[row.company_id, row.week][1] += row.required_equipment
                if all(
                    s <= limits[key][0] and e <= limits[key][1] for key, (s, e) in demand.items()
                ):
                    objectives.append(sum(option.profit_vnd for _, option in picked))
        assert decision.profit_vnd == max(objectives)
