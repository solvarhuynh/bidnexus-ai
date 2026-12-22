from collections import defaultdict
from datetime import datetime
from itertools import combinations, pairwise
from typing import Annotated, Literal, Self

from pydantic import AwareDatetime, Field, model_validator

from bidnexus.contracts.models import (
    Contract,
    EligibilityStatus,
    TimeWindow,
    VerificationStatus,
)

Identifier = Annotated[str, Field(min_length=1, max_length=100)]
Amount = Annotated[int, Field(strict=True, ge=0, le=10**14)]
Scope = Literal["AGGREGATE", "PER_MEMBER", "PER_WORK_SHARE"]
RULE_VERSION = "eligibility-v1"


class Capability(Contract):
    key: Identifier
    amount: Amount
    unit: Identifier
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    window: TimeWindow | None = None
    evidence_ids: list[Identifier] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def check_evidence(self) -> Self:
        if self.verification_status == VerificationStatus.VERIFIED and not self.evidence_ids:
            raise ValueError("verified capabilities require evidence IDs")
        if self.unit in {"person", "person_hour", "equipment_unit"} and self.window is None:
            raise ValueError("staff and equipment capabilities require an availability window")
        return self


class Commitment(Contract):
    key: Identifier
    amount: Amount
    unit: Identifier
    window: TimeWindow


class PartnerConsent(Contract):
    recipient: Identifier
    purpose: Identifier = "consortium"
    shared_fields: list[Identifier] = Field(min_length=1, max_length=80)
    window: TimeWindow
    revoked_at: AwareDatetime | None = None


class Company(Contract):
    id: Identifier
    capabilities: list[Capability] = Field(default_factory=list, max_length=40)
    commitments: list[Commitment] = Field(default_factory=list, max_length=40)
    consent: PartnerConsent | None = None
    conflicted: bool = False
    work_share: Identifier | None = None

    @model_validator(mode="after")
    def check_availability(self) -> Self:
        groups: defaultdict[tuple[str, str], list[TimeWindow | None]] = defaultdict(list)
        for capability in self.capabilities:
            groups[capability.key, capability.unit].append(capability.window)
        for windows in groups.values():
            dated = sorted(
                (window for window in windows if window is not None),
                key=lambda window: window.start,
            )
            if len(windows) > 1 and len(dated) != len(windows):
                raise ValueError("undated capacity must be a single total for its key and unit")
            if any(first.end > second.start for first, second in pairwise(dated)):
                raise ValueError("company capacity totals must not overlap for a key and unit")
        return self


class Rule(Contract):
    id: Identifier
    key: Identifier
    unit: Identifier
    minimum: Amount
    scope: Scope
    mandatory: bool = True
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    evidence_ids: list[Identifier] = Field(default_factory=list, max_length=20)
    work_share: Identifier | None = None

    @model_validator(mode="after")
    def check_rule_scope(self) -> Self:
        if (self.scope == "PER_WORK_SHARE") != (self.work_share is not None):
            raise ValueError("only work-share rules specify a work share")
        if self.verification_status == VerificationStatus.VERIFIED and not self.evidence_ids:
            raise ValueError("verified rules require evidence IDs")
        return self


class ConsortiumInput(Contract):
    anchor_id: Identifier
    companies: list[Company] = Field(min_length=1, max_length=20)
    rules: list[Rule] = Field(min_length=1, max_length=20)
    window: TimeWindow
    evaluated_at: AwareDatetime
    recipient: Identifier
    withdrawn_ids: list[Identifier] = Field(default_factory=list, max_length=20)
    max_members: Annotated[int, Field(strict=True, ge=1, le=4)] = 3

    @model_validator(mode="after")
    def check_ids(self) -> Self:
        ids = {company.id for company in self.companies}
        rule_ids = {rule.id for rule in self.rules}
        if len(ids) != len(self.companies) or len(rule_ids) != len(self.rules):
            raise ValueError("company and rule IDs must be unique")
        if self.anchor_id not in ids or not set(self.withdrawn_ids) <= ids:
            raise ValueError("anchor and withdrawn IDs must refer to companies")
        return self


class ConditionEvaluation(Contract):
    rule_id: Identifier
    key: Identifier
    unit: Identifier
    minimum: Amount
    scope: Scope
    mandatory: bool
    member_ids: list[Identifier]
    status: EligibilityStatus
    actual_minimum: int | None = None
    code: str
    evidence_ids: list[Identifier]


class MemberEvaluation(Contract):
    member_ids: list[Identifier]
    status: EligibilityStatus
    conditions: list[ConditionEvaluation] = Field(default_factory=list)
    rule_version: str = RULE_VERSION
    reasons: list[str] = Field(default_factory=list)


class ConsortiumDecision(Contract):
    status: Literal["FEASIBLE", "INFEASIBLE"]
    options: list[MemberEvaluation]
    anchor: MemberEvaluation


def _member_blocker(request: ConsortiumInput, company: Company) -> str | None:
    if company.id in request.withdrawn_ids:
        return "member_withdrawn"
    if company.conflicted:
        return "bid_conflict"
    if company.id == request.anchor_id:
        return None
    consent = company.consent
    at = request.evaluated_at
    if (
        consent is None
        or consent.recipient != request.recipient
        or consent.purpose != "consortium"
        or not consent.window.start <= at < consent.window.end
        or (consent.revoked_at is not None and consent.revoked_at <= at)
    ):
        return "consent_missing_or_inactive"
    return None


def _can_read(request: ConsortiumInput, company: Company, field: str) -> bool:
    return company.id == request.anchor_id or (
        company.consent is not None and field in company.consent.shared_fields
    )


def _active_at(window: TimeWindow | None, at: datetime) -> bool:
    return window is None or window.start <= at < window.end


def _group_condition(
    request: ConsortiumInput,
    rule: Rule,
    members: list[Company],
) -> ConditionEvaluation:
    fields = {
        "rule_id": rule.id,
        "key": rule.key,
        "unit": rule.unit,
        "minimum": rule.minimum,
        "scope": rule.scope,
        "mandatory": rule.mandatory,
        "member_ids": [member.id for member in members],
    }
    if rule.verification_status != VerificationStatus.VERIFIED:
        return ConditionEvaluation(
            **fields,
            status=EligibilityStatus.UNKNOWN,
            code="rule_unverified",
            evidence_ids=rule.evidence_ids,
        )
    if not members:
        return ConditionEvaluation(
            **fields,
            status=EligibilityStatus.UNKNOWN,
            code="work_share_unassigned",
            evidence_ids=rule.evidence_ids,
        )

    bounds = {request.window.start}
    facts: dict[Identifier, list[Capability]] = {}
    commitments: dict[Identifier, list[Commitment]] = {}
    for company in members:
        if not _can_read(request, company, rule.key):
            # Do not even inspect the values or evidence for a nonconsented field.
            continue
        facts[company.id] = [fact for fact in company.capabilities if fact.key == rule.key]
        commitments[company.id] = [
            commitment for commitment in company.commitments if commitment.key == rule.key
        ]
        bounds.update(
            point
            for item in [*facts[company.id], *commitments[company.id]]
            if item.window is not None
            for point in (item.window.start, item.window.end)
            if request.window.start < point < request.window.end
        )

    evidence = set(rule.evidence_ids)
    observations: list[int] = []
    all_complete = True
    failed = False
    uncertain = False
    for at in sorted(bounds):
        total = 0
        complete = True
        for company in members:
            active = [
                fact
                for fact in facts.get(company.id, [])
                if fact.unit == rule.unit
                and fact.verification_status == VerificationStatus.VERIFIED
                and _active_at(fact.window, at)
                and (rule.unit != "person_hour" or fact.window == request.window)
            ]
            used = [
                commitment
                for commitment in commitments.get(company.id, [])
                if _active_at(commitment.window, at)
            ]
            if not active or any(
                commitment.unit != rule.unit
                or (rule.unit == "person_hour" and commitment.window != request.window)
                for commitment in used
            ):
                complete = False
                continue
            fact = active[0]
            evidence.update(fact.evidence_ids)
            total += max(0, fact.amount - sum(commitment.amount for commitment in used))
        observations.append(total)
        all_complete &= complete
        if total < rule.minimum:
            failed |= complete
            uncertain |= not complete

    if failed:
        status, code = EligibilityStatus.FAIL, "minimum_not_met"
    elif uncertain:
        status, code = EligibilityStatus.UNKNOWN, "capacity_unconfirmed"
    else:
        status, code = EligibilityStatus.PASS, "minimum_met"
    return ConditionEvaluation(
        **fields,
        status=status,
        code=code,
        actual_minimum=min(observations) if all_complete else None,
        evidence_ids=sorted(evidence),
    )


def _rule_conditions(
    request: ConsortiumInput,
    rule: Rule,
    members: list[Company],
) -> list[ConditionEvaluation]:
    if rule.scope == "PER_MEMBER":
        return [_group_condition(request, rule, [member]) for member in members]
    if rule.scope == "PER_WORK_SHARE":
        if any(not _can_read(request, member, "work_share") for member in members):
            return [
                ConditionEvaluation(
                    rule_id=rule.id,
                    key=rule.key,
                    unit=rule.unit,
                    minimum=rule.minimum,
                    scope=rule.scope,
                    mandatory=rule.mandatory,
                    member_ids=[member.id for member in members],
                    status=EligibilityStatus.UNKNOWN,
                    code="work_share_unconfirmed",
                    evidence_ids=rule.evidence_ids,
                )
            ]
        members = [member for member in members if member.work_share == rule.work_share]
    return [_group_condition(request, rule, members)]


def evaluate_members(request: ConsortiumInput, member_ids: list[Identifier]) -> MemberEvaluation:
    companies = {company.id: company for company in request.companies}
    ids = set(member_ids)
    if not ids or len(ids) != len(member_ids) or not ids <= companies.keys():
        raise ValueError("provide unique known members")

    ordered_ids = sorted(member_ids)
    members = [companies[member_id] for member_id in ordered_ids]
    blockers = sorted(
        {reason for member in members if (reason := _member_blocker(request, member)) is not None}
    )
    if blockers:
        return MemberEvaluation(
            member_ids=ordered_ids,
            status=EligibilityStatus.FAIL,
            reasons=blockers,
        )

    conditions = [
        condition
        for rule in request.rules
        for condition in _rule_conditions(request, rule, members)
    ]
    mandatory = [condition for condition in conditions if condition.mandatory]
    status = EligibilityStatus.UNKNOWN
    if any(condition.status == EligibilityStatus.FAIL for condition in mandatory):
        status = EligibilityStatus.FAIL
    elif mandatory and all(condition.status == EligibilityStatus.PASS for condition in mandatory):
        status = EligibilityStatus.PASS

    reasons = sorted(
        {condition.code for condition in mandatory if condition.status != EligibilityStatus.PASS}
    )
    return MemberEvaluation(
        member_ids=ordered_ids,
        status=status,
        conditions=conditions,
        reasons=reasons if mandatory else ["no_verified_mandatory_rules"],
    )


def search_consortia(request: ConsortiumInput) -> ConsortiumDecision:
    anchor = evaluate_members(request, [request.anchor_id])
    anchor_company = next(
        company for company in request.companies if company.id == request.anchor_id
    )
    if _member_blocker(request, anchor_company) is not None:
        return ConsortiumDecision(status="INFEASIBLE", options=[], anchor=anchor)

    partners = sorted(
        company.id
        for company in request.companies
        if company.id != request.anchor_id and _member_blocker(request, company) is None
    )
    options: list[MemberEvaluation] = []
    if anchor.status == EligibilityStatus.PASS:
        options.append(anchor)
    for num_partners in range(1, request.max_members):
        for candidate in combinations(partners, num_partners):
            evaluation = evaluate_members(request, [request.anchor_id, *candidate])
            if evaluation.status == EligibilityStatus.PASS:
                options.append(evaluation)
    return ConsortiumDecision(
        status="FEASIBLE" if options else "INFEASIBLE",
        options=options,
        anchor=anchor,
    )
