from collections import defaultdict
from datetime import UTC, date, datetime, time, timedelta
from time import perf_counter
from typing import Annotated, Any, Literal, Self

from bidnexus_contracts.models import (
    BasisPoints,
    Contract,
    EligibilityStatus,
    TimeWindow,
    VerificationStatus,
)
from bidnexus_contracts.requirements import VerifiedRequirement
from pydantic import Field, field_validator, model_validator

from bidnexus_decision.consortium import (
    Capability,
    Company,
    ConditionEvaluation,
    ConsortiumInput,
    PartnerConsent,
    Rule,
    evaluate_members,
)
from bidnexus_decision.portfolio import (
    Bid,
    Money,
    PortfolioDecision,
    PortfolioInput,
    floor_price,
    solve_portfolio,
)
from bidnexus_decision.simulation import CostRisk, SimulationInput, estimate_cost_risk, simulate

CompanyId = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")]
TenderId = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,48}$")]
OptionId = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,30}$")]
Units = Annotated[int, Field(strict=True, ge=0, le=10**7)]
Rate = Annotated[int, Field(strict=True, ge=0, le=10**9)]
Resource = Literal["staff", "equipment"]
Status = EligibilityStatus
MAX_SOLVER_COST = 10**14
RESOURCE_KEYS: tuple[Resource, ...] = ("staff", "equipment")
RULE_CATEGORIES = {
    "personnel": ("staff", "person"),
    "equipment": ("equipment", "equipment_unit"),
    "similar_contracts": ("similar_contracts", "contract"),
}


def _monday(value: date) -> date:
    if value.weekday() != 0 or not 1900 <= value.year <= 9998:
        raise ValueError("provide the Monday of a week between 1900 and 9998")
    return value


class WeekCapacity(Contract):
    week: date
    staff: Units
    equipment: Units

    _check_week = field_validator("week")(_monday)


class ContractAllocation(WeekCapacity):
    contract_id: Annotated[str, Field(min_length=1, max_length=80)]


class CompanyInput(Contract):
    id: CompanyId
    weeks: list[WeekCapacity] = Field(min_length=1, max_length=32)
    commitments: list[ContractAllocation] = Field(default_factory=list, max_length=80)
    similar_contracts: Units | None = None
    labor_rate_vnd: Rate
    equipment_rate_vnd: Rate
    material_rate_vnd: Rate
    fixed_overhead_vnd: Money = 0
    transportation_rate_vnd: Rate = 0
    contingency_bps: BasisPoints = 0
    consent: PartnerConsent | None = None
    conflicted: bool = False

    @model_validator(mode="after")
    def check_weeks(self) -> Self:
        weeks = {row.week for row in self.weeks}
        allocations = {(row.contract_id, row.week) for row in self.commitments}
        if len(weeks) != len(self.weeks) or len(allocations) != len(self.commitments):
            raise ValueError("capacity weeks and existing contract weeks must be unique")
        if any(row.week not in weeks for row in self.commitments):
            raise ValueError("existing contract allocation must have a capacity row")
        return self


class WorkShare(Contract):
    company_id: CompanyId
    workload_bps: Annotated[int, Field(strict=True, ge=1, le=10_000)]
    revenue_bps: Annotated[int, Field(strict=True, ge=0, le=10_000)]
    work_share: Annotated[str, Field(min_length=1, max_length=80)] | None = None


class ConsortiumOption(Contract):
    id: OptionId
    members: list[WorkShare] = Field(min_length=2, max_length=4)

    @model_validator(mode="after")
    def check_members(self) -> Self:
        if self.id == "independent":
            raise ValueError("independent is reserved")
        if len({member.company_id for member in self.members}) != len(self.members):
            raise ValueError("consortium company IDs must be unique")
        for field in ("workload_bps", "revenue_bps"):
            if sum(getattr(member, field) for member in self.members) != 10_000:
                raise ValueError("workload and revenue shares must each total 10000 bps")
        return self


class TenderAssumptions(Contract):
    tender_id: TenderId
    start_week: date
    weeks: Annotated[int, Field(strict=True, ge=1, le=12)]
    workload_units: Annotated[int, Field(strict=True, ge=1, le=10**7)]
    revenue_vnd: Annotated[int, Field(strict=True, ge=1, le=10**14)]
    hours_per_week: Annotated[int, Field(strict=True, ge=1, le=168)]
    units_per_person_hour: Annotated[int, Field(strict=True, ge=1, le=10**4)]
    units_per_equipment_hour: Annotated[int, Field(strict=True, ge=0, le=10**4)] = 0
    cost_adjustment_vnd: Annotated[int, Field(strict=True, ge=-(10**12), le=10**12)] = 0
    consortia: list[ConsortiumOption] = Field(default_factory=list, max_length=3)
    cost_variation_bps: BasisPoints = 500
    risk_seed: Annotated[int, Field(strict=True, ge=0, le=2**32 - 1)] = 0
    risk_samples: Annotated[int, Field(strict=True, ge=1, le=512)] = 128

    _check_week = field_validator("start_week")(_monday)


class DecisionInput(Contract):
    anchor_id: CompanyId
    companies: list[CompanyInput] = Field(min_length=1, max_length=10)
    tenders: list[TenderAssumptions] = Field(min_length=1, max_length=12)
    minimum_margin_bps: BasisPoints = 0
    budget_vnd: Money | None = None
    withdrawn_ids: list[CompanyId] = Field(default_factory=list, max_length=10)
    forced_ids: list[TenderId] = Field(default_factory=list, max_length=12)
    excluded_ids: list[TenderId] = Field(default_factory=list, max_length=12)
    locked_ids: list[TenderId] = Field(default_factory=list, max_length=12)

    @model_validator(mode="after")
    def check_references(self) -> Self:
        companies = {company.id for company in self.companies}
        tenders = {tender.tender_id for tender in self.tenders}
        if len(companies) != len(self.companies) or len(tenders) != len(self.tenders):
            raise ValueError("company and tender IDs must be unique")
        if self.anchor_id not in companies or not set(self.withdrawn_ids) <= companies:
            raise ValueError("anchor and withdrawn IDs must refer to companies")
        if self.anchor_id in self.withdrawn_ids:
            raise ValueError("the anchor cannot withdraw from its own decision workspace")
        controls = self.forced_ids + self.excluded_ids + self.locked_ids
        if not set(controls) <= tenders or len(controls) != len(set(controls)):
            raise ValueError("forced, excluded and locked tenders must be known and disjoint")
        for tender in self.tenders:
            if len({option.id for option in tender.consortia}) != len(tender.consortia):
                raise ValueError("consortium option IDs must be unique within a tender")
            for option in tender.consortia:
                members = {member.company_id for member in option.members}
                if self.anchor_id not in members or not members <= companies:
                    raise ValueError("consortium must include the anchor and known companies")
        return self


class TenderRequirements(Contract):
    tender_id: TenderId
    title: str
    review_complete: bool
    needs_ocr: bool
    requirements: list[VerifiedRequirement] = Field(max_length=100)

    @model_validator(mode="after")
    def check_source(self) -> Self:
        ids = {row.requirement_id for row in self.requirements}
        documents = {(row.document_id, row.document_version) for row in self.requirements}
        if (
            len(ids) != len(self.requirements)
            or len(documents) > 1
            or any(row.tender_id != self.tender_id for row in self.requirements)
        ):
            raise ValueError("provide current, unique requirements of one tender document version")
        return self


class RemainingCapacity(Contract):
    company_id: CompanyId
    week: date
    total_staff: int
    total_equipment: int
    allocated_staff: int
    allocated_equipment: int
    available_staff: int
    available_equipment: int
    conflicts: list[str]
    overallocated_staff: int
    overallocated_equipment: int


class Assignment(Contract):
    company_id: CompanyId
    week: date
    workload_units: int
    required_staff: int
    required_equipment: int
    available_staff: int | None
    available_equipment: int | None
    staff_shortage: int | None
    equipment_shortage: int | None
    conflicts: list[str]
    estimated_hours: int | None
    available_hours_estimate: int | None
    available_throughput_units_per_hour: int | None
    shortage_units: int | None
    sla_hours: int
    meets_sla: bool


class Condition(Contract):
    requirement_id: str
    status: Status
    code: str
    mandatory: bool
    page_number: int
    evidence_text: str
    member_ids: list[CompanyId] = Field(default_factory=list)
    actual_minimum: int | None = None


class CostBreakdown(Contract):
    labor_vnd: int
    equipment_vnd: int
    materials_vnd: int
    fixed_overhead_vnd: int
    transportation_vnd: int
    contingency_vnd: int
    cost_adjustment_vnd: int
    total_vnd: int


class MemberEconomics(Contract):
    company_id: CompanyId
    revenue_vnd: int
    cost_breakdown: CostBreakdown
    profit_vnd: int


class Alternative(Contract):
    id: str
    member_ids: list[CompanyId]
    eligibility: Status
    shares: list[WorkShare]
    conditions: list[Condition] = Field(default_factory=list)
    weeks: list[Assignment] = Field(default_factory=list)
    member_economics: list[MemberEconomics] = Field(default_factory=list)
    cost_breakdown: CostBreakdown | None = None
    cost_vnd: int | None = None
    revenue_vnd: int | None = None
    profit_vnd: int | None = None
    margin_bps: int | None = None
    floor_price_vnd: int | None = None
    cost_risk: CostRisk | None = None
    reasons: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class TenderDecision(Contract):
    tender_id: TenderId
    title: str
    eligibility: Status
    alternatives: list[Alternative]
    selection_reason: str


class DecisionResult(PortfolioDecision):
    selected_tender_ids: list[TenderId]
    tenders: list[TenderDecision]
    capacity: list[RemainingCapacity]
    cost_policy: Literal["nominal_cost_risk_percentiles_for_context"] = (
        "nominal_cost_risk_percentiles_for_context"
    )
    objective: Literal["anchor_profit_vnd"] = "anchor_profit_vnd"
    optimisation_ms: float


def _ceil(numerator: int, denominator: int) -> int:
    return -(-numerator // denominator)


def _week_window(start: date, weeks: int = 1) -> TimeWindow:
    return TimeWindow(
        start=datetime.combine(start, time.min, UTC),
        end=datetime.combine(start + timedelta(weeks=weeks), time.min, UTC),
    )


def _capacity(company: CompanyInput, include_conflicts: bool) -> list[RemainingCapacity]:
    commitments: defaultdict[date, list[ContractAllocation]] = defaultdict(list)
    for row in company.commitments:
        commitments[row.week].append(row)
    rows = []
    for week in sorted(company.weeks, key=lambda row: row.week):
        current = commitments[week.week]
        staff_used = sum(item.staff for item in current)
        equipment_used = sum(item.equipment for item in current)
        rows.append(
            RemainingCapacity(
                company_id=company.id,
                week=week.week,
                total_staff=week.staff,
                total_equipment=week.equipment,
                allocated_staff=staff_used,
                allocated_equipment=equipment_used,
                available_staff=max(0, week.staff - staff_used),
                available_equipment=max(0, week.equipment - equipment_used),
                overallocated_staff=max(0, staff_used - week.staff),
                overallocated_equipment=max(0, equipment_used - week.equipment),
                conflicts=[item.contract_id for item in current if item.staff or item.equipment]
                if include_conflicts
                else [],
            )
        )
    return rows


def _partner_blocker(
    company: CompanyInput, inputs: DecisionInput, evaluated_at: datetime
) -> str | None:
    if company.conflicted:
        return "bid_conflict"
    if company.id == inputs.anchor_id:
        return None
    if company.id in inputs.withdrawn_ids:
        return "member_withdrawn"
    consent = company.consent
    if (
        consent is None
        or consent.recipient != inputs.anchor_id
        or consent.purpose != "consortium"
        or not consent.window.start <= evaluated_at < consent.window.end
        or (consent.revoked_at is not None and consent.revoked_at <= evaluated_at)
    ):
        return "consent_missing_or_inactive"
    if not {"staff", "equipment", "cost", "work_share"} <= set(consent.shared_fields):
        return "consent_fields_missing"
    return None


def _company_facts(
    company: CompanyInput,
    member: WorkShare,
    window: TimeWindow,
    capacities: dict[tuple[str, date], RemainingCapacity],
) -> Company:
    capabilities = [
        Capability(
            key=resource,
            amount=getattr(capacities[company.id, week.week], f"available_{resource}"),
            unit=unit,
            window=_week_window(week.week),
            verification_status=VerificationStatus.VERIFIED,
            evidence_ids=[f"manual:{company.id}:{week.week}"],
        )
        for week in company.weeks
        if window.start.date() <= week.week < window.end.date()
        for resource, unit in (("staff", "person"), ("equipment", "equipment_unit"))
    ]
    if company.similar_contracts is not None:
        capabilities.append(
            Capability(
                key="similar_contracts",
                unit="contract",
                amount=company.similar_contracts,
                verification_status=VerificationStatus.VERIFIED,
                evidence_ids=[f"manual:{company.id}:similar_contracts"],
            )
        )
    return Company(
        id=company.id,
        capabilities=capabilities,
        work_share=member.work_share,
        consent=company.consent,
        conflicted=company.conflicted,
    )


def _condition(rule: VerifiedRequirement, status: Status, code: str, **detail: Any) -> Condition:
    return Condition(
        requirement_id=rule.requirement_id,
        status=status,
        code=code,
        page_number=rule.page_number,
        evidence_text=rule.evidence_text,
        mandatory=rule.mandatory,
        **detail,
    )


def _numeric_rule(rule: VerifiedRequirement) -> Rule | None:
    category = RULE_CATEGORIES.get(rule.requirement_type)
    if (
        category is None
        or rule.unit != category[1]
        or rule.operator != "gte"
        or rule.threshold is None
        or rule.applicability is None
    ):
        return None
    return Rule(
        id=rule.requirement_id,
        key=category[0],
        unit=category[1],
        minimum=rule.threshold,
        scope=rule.applicability,
        work_share=rule.work_share,
        mandatory=rule.mandatory,
        verification_status=VerificationStatus.VERIFIED,
        evidence_ids=[f"{rule.document_id}:{rule.page_number}:{rule.requirement_version}"],
    )


def _matches_operator(value: int, operator: str, threshold: int) -> bool:
    return {"gte": value >= threshold, "eq": value == threshold, "lte": value <= threshold}[
        operator
    ]


def _direct_condition(
    rule: VerifiedRequirement, tender: TenderAssumptions, assignments: list[Assignment]
) -> Condition:
    if rule.applicability != "AGGREGATE" or rule.threshold is None or rule.operator is None:
        return _condition(rule, Status.UNKNOWN, "unsupported_requirement")
    if (rule.requirement_type, rule.unit) == ("contract_duration", "week"):
        value = tender.weeks
    elif (rule.requirement_type, rule.unit) == ("working_schedule", "hour"):
        value = tender.hours_per_week
    elif (rule.requirement_type, rule.unit) == (
        "service_quality",
        "hour",
    ) and rule.operator == "lte":
        if any(row.available_staff is None for row in assignments):
            return _condition(rule, Status.UNKNOWN, "capacity_unconfirmed")
        if any(row.available_hours_estimate is None for row in assignments):
            return _condition(rule, Status.FAIL, "schedule_requirement_not_met")
        value = max((row.available_hours_estimate or 0 for row in assignments), default=0)
    else:
        return _condition(rule, Status.UNKNOWN, "unsupported_requirement")
    passed = _matches_operator(value, rule.operator, rule.threshold)
    return _condition(
        rule,
        Status.PASS if passed else Status.FAIL,
        "schedule_requirement_met" if passed else "schedule_requirement_not_met",
        actual_minimum=value,
    )


def _distribute(amount: int, shares: list[WorkShare], key: str) -> dict[str, int]:
    quotas = {share.company_id: amount * getattr(share, key) for share in shares}
    amounts = {member: quota // 10_000 for member, quota in quotas.items()}
    order = sorted(quotas, key=lambda member: (-(quotas[member] % 10_000), member))
    for member in order[: amount - sum(amounts.values())]:
        amounts[member] += 1
    return amounts


def _resource_floor(
    needs: dict[str, int],
    available: dict[str, int],
    members: list[WorkShare],
    rules: list[Rule],
    resource: Resource,
) -> None:
    # Meet the narrower minima first so their assignments can count to an aggregate minimum.
    scope_order = {"PER_MEMBER": 0, "PER_WORK_SHARE": 1, "AGGREGATE": 2}
    for rule in sorted(rules, key=lambda item: (scope_order[item.scope], -item.minimum, item.id)):
        if not rule.mandatory or rule.key != resource:
            continue
        ids = [
            member.company_id
            for member in members
            if rule.scope != "PER_WORK_SHARE" or member.work_share == rule.work_share
        ]
        if rule.scope == "PER_MEMBER":
            for member in ids:
                needs[member] = max(needs[member], rule.minimum)
            continue
        extra = max(0, rule.minimum - sum(needs[member] for member in ids))
        for member in sorted(ids, key=lambda key: (available[key] - needs[key], key), reverse=True):
            if not extra:
                break
            spare = max(0, available[member] - needs[member])
            assigned = min(extra, spare)
            needs[member] += assigned
            extra -= assigned
        if extra and ids:
            needs[sorted(ids)[0]] += extra


def _simulate_week(
    tender: TenderAssumptions,
    week: date,
    hours: int,
    workload: dict[str, int],
    members: list[WorkShare],
    capacities: dict[tuple[str, date], RemainingCapacity],
    rules: list[Rule],
) -> list[Assignment]:
    rows = {member: capacities.get((member, week)) for member in workload}
    requested: dict[str, dict[str, int]] = {}
    for resource, productivity in (
        ("staff", tender.units_per_person_hour),
        ("equipment", tender.units_per_equipment_hour),
    ):
        need = {
            member: _ceil(units, hours * productivity) if productivity else 0
            for member, units in workload.items()
        }
        available = {
            member: getattr(row, f"available_{resource}") if row else 0
            for member, row in rows.items()
        }
        _resource_floor(need, available, members, rules, resource)
        requested[resource] = need
    assignments = []
    for member in workload:
        staff, equipment = (requested[resource][member] for resource in RESOURCE_KEYS)
        assumptions = SimulationInput(
            workload_units=workload[member],
            staff=min(staff, 10**7),
            equipment=min(equipment, 10**7),
            unit_capacity_per_person_hour=tender.units_per_person_hour,
            unit_capacity_per_equipment_hour=tender.units_per_equipment_hour,
            sla_hours=hours,
            base_cost_vnd=0,
            cost_per_workload_unit_vnd=0,
        )
        planned = simulate(assumptions)
        row = rows[member]
        deliverable = (
            simulate(
                assumptions.model_copy(
                    update={
                        "staff": min(staff, row.available_staff),
                        "equipment": min(equipment, row.available_equipment),
                    }
                )
            )
            if row is not None
            else None
        )
        assignments.append(
            Assignment(
                company_id=member,
                week=week,
                workload_units=workload[member],
                required_staff=staff,
                required_equipment=equipment,
                available_staff=row.available_staff if row else None,
                available_equipment=row.available_equipment if row else None,
                staff_shortage=max(0, staff - row.available_staff) if row else None,
                equipment_shortage=max(0, equipment - row.available_equipment) if row else None,
                conflicts=row.conflicts if row else [],
                estimated_hours=planned.estimated_hours,
                available_hours_estimate=deliverable.estimated_hours if deliverable else None,
                available_throughput_units_per_hour=(
                    deliverable.capacity_units_per_hour if deliverable else None
                ),
                shortage_units=deliverable.shortage_units if deliverable else None,
                sla_hours=hours,
                meets_sla=bool(deliverable and deliverable.meets_sla),
            )
        )
    return assignments


def _estimate(
    company: CompanyInput,
    tender: TenderAssumptions,
    weeks: list[Assignment],
    adjustment: int,
) -> CostBreakdown:
    workloads = sum(row.workload_units for row in weeks)
    person_hours = sum(
        max(
            _ceil(row.workload_units, tender.units_per_person_hour),
            row.required_staff * (row.estimated_hours or 0),
        )
        for row in weeks
    )
    equipment_hours = sum(row.required_equipment * row.sla_hours for row in weeks)
    labor = person_hours * company.labor_rate_vnd
    equipment = equipment_hours * company.equipment_rate_vnd
    materials = workloads * company.material_rate_vnd
    transportation = (
        sum(bool(row.required_staff or row.required_equipment) for row in weeks)
        * company.transportation_rate_vnd
    )
    subtotal = labor + equipment + materials + company.fixed_overhead_vnd + transportation
    contingency = _ceil(subtotal * company.contingency_bps, 10_000)
    return CostBreakdown(
        labor_vnd=labor,
        equipment_vnd=equipment,
        materials_vnd=materials,
        fixed_overhead_vnd=company.fixed_overhead_vnd,
        transportation_vnd=transportation,
        contingency_vnd=contingency,
        cost_adjustment_vnd=adjustment,
        total_vnd=subtotal + contingency + adjustment,
    )


def _conditions(
    source: TenderRequirements,
    tender: TenderAssumptions,
    rules: list[Rule],
    companies: list[Company],
    inputs: DecisionInput,
    window: TimeWindow,
    evaluated_at: datetime,
    assignments: list[Assignment],
) -> list[Condition]:
    by_rule: defaultdict[str, list[ConditionEvaluation]] = defaultdict(list)
    for start in range(0, len(rules), 20):
        result = evaluate_members(
            ConsortiumInput(
                anchor_id=inputs.anchor_id,
                companies=companies,
                rules=rules[start : start + 20],
                window=window,
                evaluated_at=evaluated_at,
                recipient=inputs.anchor_id,
                max_members=len(companies),
            ),
            [company.id for company in companies],
        )
        for item in result.conditions:
            by_rule[item.rule_id].append(item)
    output = []
    for rule in source.requirements:
        if rule.verification_status != VerificationStatus.VERIFIED:
            output.append(_condition(rule, Status.UNKNOWN, "rule_unverified"))
        elif rule.requirement_id in by_rule:
            output.extend(
                _condition(
                    rule,
                    item.status,
                    item.code,
                    member_ids=item.member_ids,
                    actual_minimum=item.actual_minimum,
                )
                for item in by_rule[rule.requirement_id]
            )
        else:
            output.append(_direct_condition(rule, tender, assignments))
    return output


def _eligibility(
    conditions: list[Condition],
    assignments: list[Assignment],
    source: TenderRequirements,
) -> tuple[Status, list[str]]:
    reasons = set()
    if not source.review_complete:
        reasons.add("review_incomplete")
    if source.needs_ocr:
        reasons.add("needs_ocr")
    mandatory = [item for item in conditions if item.mandatory]
    if not mandatory:
        reasons.add("no_mandatory_requirements")
    reasons.update(item.code for item in mandatory if item.status == Status.UNKNOWN)
    if any(row.available_staff is None for row in assignments):
        reasons.add("capacity_unconfirmed")
    if reasons:
        return Status.UNKNOWN, sorted(reasons)
    reasons.update(item.code for item in mandatory if item.status == Status.FAIL)
    if any(row.staff_shortage or row.equipment_shortage for row in assignments):
        reasons.add("weekly_capacity_shortage")
    if any(not row.meets_sla for row in assignments):
        reasons.add("operational_throughput_shortfall")
    return (Status.FAIL, sorted(reasons)) if reasons else (Status.PASS, [])


def _alternative(
    inputs: DecisionInput,
    tender: TenderAssumptions,
    source: TenderRequirements,
    option_id: str,
    shares: list[WorkShare],
    companies: dict[str, CompanyInput],
    capacities: dict[tuple[str, date], RemainingCapacity],
    evaluated_at: datetime,
) -> Alternative:
    fields: dict[str, Any] = {
        "id": f"{tender.tender_id}:{option_id}",
        "member_ids": [item.company_id for item in shares],
        "shares": shares,
    }
    blockers = {
        reason
        for member in fields["member_ids"]
        if (reason := _partner_blocker(companies[member], inputs, evaluated_at))
    }
    if blockers:
        return Alternative(**fields, eligibility=Status.FAIL, reasons=sorted(blockers))
    rules = [
        rule
        for item in source.requirements
        if item.verification_status == VerificationStatus.VERIFIED
        and (rule := _numeric_rule(item)) is not None
    ]
    deadlines = [
        rule.threshold
        for rule in source.requirements
        if rule.mandatory
        and rule.verification_status == VerificationStatus.VERIFIED
        and rule.requirement_type == "service_quality"
        and rule.applicability == "AGGREGATE"
        and rule.operator == "lte"
        and rule.unit == "hour"
        and rule.threshold is not None
    ]
    hours = max(1, min([tender.hours_per_week, *deadlines]))
    base, remainder = divmod(tender.workload_units, tender.weeks)
    window = _week_window(tender.start_week, tender.weeks)
    assignments = [
        row
        for offset in range(tender.weeks)
        for row in _simulate_week(
            tender,
            tender.start_week + timedelta(weeks=offset),
            hours,
            _distribute(base + (offset < remainder), shares, "workload_bps"),
            shares,
            capacities,
            rules,
        )
    ]
    conditions = _conditions(
        source,
        tender,
        rules,
        [
            _company_facts(companies[member.company_id], member, window, capacities)
            for member in shares
        ],
        inputs,
        window,
        evaluated_at,
        assignments,
    )
    eligibility, reasons = _eligibility(conditions, assignments, source)
    warnings = {
        item.code for item in conditions if not item.mandatory and item.status != Status.PASS
    }
    for row in assignments:
        capacity = capacities.get((row.company_id, row.week))
        if capacity and (capacity.overallocated_staff or capacity.overallocated_equipment):
            warnings.add("existing_contracts_overallocated")
    revenue = _distribute(tender.revenue_vnd, shares, "revenue_bps")
    economy = []
    for member in fields["member_ids"]:
        cost = _estimate(
            companies[member],
            tender,
            [row for row in assignments if row.company_id == member],
            tender.cost_adjustment_vnd if member == inputs.anchor_id else 0,
        )
        economy.append(
            MemberEconomics(
                company_id=member,
                revenue_vnd=revenue[member],
                cost_breakdown=cost,
                profit_vnd=revenue[member] - cost.total_vnd,
            )
        )
    anchor = next(item for item in economy if item.company_id == inputs.anchor_id)
    total = anchor.cost_breakdown.total_vnd
    floor = floor_price(total, inputs.minimum_margin_bps) if total >= 0 else None
    if floor is None or total > MAX_SOLVER_COST:
        reasons.append("cost_outside_solver_range")
        eligibility = Status.FAIL if eligibility == Status.PASS else eligibility
    elif not anchor.revenue_vnd or anchor.revenue_vnd < floor:
        reasons.append("minimum_margin")
    return Alternative(
        **fields,
        eligibility=eligibility,
        conditions=conditions,
        weeks=assignments,
        reasons=reasons,
        warnings=sorted(warnings),
        member_economics=economy,
        cost_breakdown=anchor.cost_breakdown,
        cost_vnd=total,
        revenue_vnd=anchor.revenue_vnd,
        profit_vnd=anchor.profit_vnd,
        floor_price_vnd=floor,
        margin_bps=anchor.profit_vnd * 10_000 // anchor.revenue_vnd if anchor.revenue_vnd else None,
        cost_risk=(
            estimate_cost_risk(
                total, tender.risk_seed, tender.cost_variation_bps, tender.risk_samples
            )
            if floor is not None
            else None
        ),
    )


def _resource_key(company_id: str, week: date, resource: Resource) -> str:
    return f"{company_id}:{week.isoformat()}:{resource}"


def _bid(alternative: Alternative, tender: TenderAssumptions) -> Bid:
    return Bid(
        id=alternative.id,
        revenue_vnd=alternative.revenue_vnd,
        cost_vnd=alternative.cost_vnd,
        staff=0,
        eligibility=alternative.eligibility,
        conflict_group=tender.tender_id,
        window=_week_window(tender.start_week, tender.weeks),
        resource_demands={
            _resource_key(row.company_id, row.week, resource): getattr(row, f"required_{resource}")
            for row in alternative.weeks
            for resource in RESOURCE_KEYS
        },
    )


def _tender_status(alternatives: list[Alternative]) -> Status:
    if any(item.eligibility == Status.PASS for item in alternatives):
        return Status.PASS
    if any(item.eligibility == Status.UNKNOWN for item in alternatives):
        return Status.UNKNOWN
    return Status.FAIL


def _selection_reason(
    status: str,
    selected: bool,
    excluded: bool,
    options: list[Alternative],
) -> str:
    if selected:
        return "selected"
    if excluded:
        return "excluded"
    passed = [option for option in options if option.eligibility == Status.PASS]
    if not passed:
        return "eligibility_not_pass"
    if all("minimum_margin" in option.reasons for option in passed):
        return "minimum_margin"
    return "portfolio_tradeoff" if status in {"OPTIMAL", "FEASIBLE"} else "no_feasible_decision"


def calculate_decision(
    inputs: DecisionInput,
    tenders: list[TenderRequirements],
    *,
    evaluated_at: datetime | None = None,
) -> DecisionResult:
    started = perf_counter()
    evaluated_at = evaluated_at or datetime.now(UTC)
    sources = {item.tender_id: item for item in tenders}
    if len(sources) != len(tenders) or set(sources) != {item.tender_id for item in inputs.tenders}:
        raise ValueError("verified requirement sources must match the tender inputs")
    companies = {company.id: company for company in inputs.companies}
    capacity = [
        row
        for company in inputs.companies
        if _partner_blocker(company, inputs, evaluated_at) is None
        for row in _capacity(
            company,
            company.id == inputs.anchor_id
            or bool(company.consent and "commitment_ids" in company.consent.shared_fields),
        )
    ]
    capacities = {(row.company_id, row.week): row for row in capacity}
    alternatives = {}
    bids = []
    for tender in inputs.tenders:
        source = sources[tender.tender_id]
        independent = WorkShare(
            company_id=inputs.anchor_id, workload_bps=10_000, revenue_bps=10_000
        )
        options = {"independent": [independent]}
        options.update({option.id: option.members for option in tender.consortia})
        alternatives[tender.tender_id] = [
            _alternative(inputs, tender, source, key, members, companies, capacities, evaluated_at)
            for key, members in options.items()
        ]
        bids.extend(
            _bid(item, tender)
            for item in alternatives[tender.tender_id]
            if item.eligibility == Status.PASS
        )

    solved = solve_portfolio(
        PortfolioInput(
            bids=bids,
            staff_capacity=0,
            minimum_margin_bps=inputs.minimum_margin_bps,
            budget_vnd=inputs.budget_vnd,
            forced_groups=inputs.forced_ids,
            excluded_ids=[bid.id for bid in bids if bid.conflict_group in inputs.excluded_ids],
            resource_limits={
                _resource_key(row.company_id, row.week, resource): getattr(
                    row, f"available_{resource}"
                )
                for row in capacity
                for resource in RESOURCE_KEYS
            },
        )
    )
    selected = set(solved.selected)
    selected_tender_ids = [bid.conflict_group for bid in bids if bid.id in selected]
    decisions = [
        TenderDecision(
            tender_id=tender.tender_id,
            title=sources[tender.tender_id].title,
            eligibility=_tender_status(alternatives[tender.tender_id]),
            alternatives=alternatives[tender.tender_id],
            selection_reason=_selection_reason(
                solved.status,
                tender.tender_id in selected_tender_ids,
                tender.tender_id in inputs.excluded_ids,
                alternatives[tender.tender_id],
            ),
        )
        for tender in inputs.tenders
    ]
    chosen_usage: defaultdict[tuple[date, str], int] = defaultdict(int)
    for decision in decisions:
        for option in decision.alternatives:
            if option.id not in selected:
                continue
            for row in option.weeks:
                if row.company_id == inputs.anchor_id:
                    for resource in RESOURCE_KEYS:
                        chosen_usage[row.week, resource] += getattr(row, f"required_{resource}")
    peaks = {
        f"peak_{resource}": (
            max((units for (_, key), units in chosen_usage.items() if key == resource), default=0)
            if solved.profit_vnd is not None
            else None
        )
        for resource in RESOURCE_KEYS
    }
    return DecisionResult(
        **solved.model_dump(exclude={"elapsed_ms", "peak_staff", "peak_equipment"}),
        **peaks,
        selected_tender_ids=selected_tender_ids,
        tenders=decisions,
        capacity=capacity,
        elapsed_ms=round((perf_counter() - started) * 1000, 3),
        optimisation_ms=solved.elapsed_ms,
    )
