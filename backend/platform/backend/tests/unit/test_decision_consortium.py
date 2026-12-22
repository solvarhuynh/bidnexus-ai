import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from bidnexus.contracts.models import TimeWindow
from bidnexus.decision.consortium import (
    Capability,
    Commitment,
    Company,
    ConsortiumInput,
    PartnerConsent,
    Rule,
    evaluate_members,
    search_consortia,
)

FIXTURE = Path(__file__).resolve().parents[5] / "data/synthetic/demo-cases.json"


@pytest.fixture
def request_for_demo() -> ConsortiumInput:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    window = TimeWindow.model_validate(data["portfolio"]["capacity"]["window"])
    requirements = data["consortium"]["requirements"]
    units = {"staff": "person", "similar_contracts": "contract"}
    return ConsortiumInput(
        anchor_id="X",
        window=window,
        evaluated_at=window.start,
        recipient="workspace-X",
        rules=[
            Rule(
                id=f"D-{key}",
                key=key,
                unit=unit,
                minimum=requirements[f"minimum_{key}"],
                scope="AGGREGATE",
                verification_status="VERIFIED",
                evidence_ids=[f"rule-{key}"],
            )
            for key, unit in units.items()
        ],
        companies=[
            Company(
                id=row["id"],
                capabilities=[
                    Capability(
                        key=key,
                        amount=row[key],
                        unit=unit,
                        window=window,
                        verification_status="VERIFIED",
                        evidence_ids=[f"{row['id']}-{key}"],
                    )
                    for key, unit in units.items()
                ],
                consent=PartnerConsent(
                    recipient="workspace-X",
                    shared_fields=list(units),
                    window=window,
                ),
            )
            for row in data["consortium"]["companies"]
        ],
    )


def test_consortium_rechecks_all_requirements_after_withdrawal(request_for_demo) -> None:
    request = request_for_demo
    assert evaluate_members(request, ["X", "Y"]).status == "PASS"
    assert evaluate_members(request, ["X", "Z"]).status == "PASS"
    yz = evaluate_members(request, ["Y", "Z"])
    assert yz.status == "FAIL"
    assert [condition.status for condition in yz.conditions] == ["PASS", "FAIL"]
    assert all("X" in option.member_ids for option in search_consortia(request).options)

    request.withdrawn_ids = ["Y"]
    result = search_consortia(request)
    assert result.status == "FEASIBLE"
    assert [option.member_ids for option in result.options] == [["X", "Z"]]
    request.withdrawn_ids = ["Y", "Z"]
    assert search_consortia(request).status == "INFEASIBLE"


def test_consent_and_conflicts_block_before_disclosing_evidence(request_for_demo) -> None:
    request = request_for_demo
    _, y, z = request.companies
    y.consent.revoked_at = request.evaluated_at
    z.conflicted = True
    assert search_consortia(request).options == []
    assert evaluate_members(request, ["X", "Y"]).reasons == ["consent_missing_or_inactive"]
    assert evaluate_members(request, ["X", "Y"]).conditions == []
    assert evaluate_members(request, ["X", "Z"]).reasons == ["bid_conflict"]

    y.consent.revoked_at = None
    y.consent.shared_fields.remove("staff")
    limited = evaluate_members(request, ["X", "Y"])
    assert limited.status == "UNKNOWN"
    assert limited.conditions[0].actual_minimum is None
    assert "Y-staff" not in limited.conditions[0].evidence_ids

    y.consent = None
    assert evaluate_members(request, ["X", "Y"]).reasons == ["consent_missing_or_inactive"]


def test_rule_verification_and_unit_mismatch_keep_capacity_unknown(request_for_demo) -> None:
    request = request_for_demo
    y_staff = request.companies[1].capabilities[0]
    y_staff.verification_status = "UNVERIFIED"
    result = evaluate_members(request, ["X", "Y"])
    assert result.status == "UNKNOWN"
    assert result.conditions[0].code == "capacity_unconfirmed"
    y_staff.verification_status = "VERIFIED"
    y_staff.unit = "person_hour"
    assert evaluate_members(request, ["X", "Y"]).status == "UNKNOWN"
    y_staff.unit = "person"
    request.rules[0].verification_status = "UNVERIFIED"
    assert evaluate_members(request, ["X", "Y"]).conditions[0].code == "rule_unverified"
    assert evaluate_members(request, ["X", "Y"]).status == "UNKNOWN"


def test_member_and_work_share_rules_are_not_implicitly_aggregate(request_for_demo) -> None:
    request = request_for_demo
    request.rules[1].scope = "PER_MEMBER"
    assert evaluate_members(request, ["X", "Y"]).status == "FAIL"
    x, y, _ = request.companies
    x.work_share = "supervision"
    y.work_share = "delivery"
    y.consent.shared_fields.append("work_share")
    request.rules[1].scope = "PER_WORK_SHARE"
    request.rules[1].work_share = "supervision"
    result = evaluate_members(request, ["X", "Y"])
    assert result.status == "PASS"
    assert result.conditions[1].member_ids == ["X"]
    request.rules[1].work_share = "delivery"
    assert evaluate_members(request, ["X", "Y"]).status == "FAIL"
    request.rules[1].work_share = "unassigned"
    assert evaluate_members(request, ["X", "Y"]).status == "UNKNOWN"


def test_commitments_overlap_only_with_their_active_window(request_for_demo) -> None:
    request = request_for_demo
    y = request.companies[1]
    midpoint = "2027-01-07T00:00:00+07:00"
    y.commitments = [
        Commitment(
            key="staff",
            amount=1,
            unit="person",
            window={
                "start": midpoint,
                "end": request.window.end,
            },
        ),
        Commitment(
            key="staff",
            amount=1,
            unit="person",
            window={
                "start": request.window.start,
                "end": midpoint,
            },
        ),
    ]
    evaluation = evaluate_members(request, ["X", "Y"])
    assert evaluation.status == "FAIL"
    assert evaluation.conditions[0].actual_minimum == 14
    y.commitments[0].window = TimeWindow(
        start=request.window.end,
        end="2027-01-12T00:00:00+07:00",
    )
    assert evaluate_members(request, ["X", "Y"]).conditions[0].actual_minimum == 14
    y.commitments[1].window = y.commitments[0].window
    assert evaluate_members(request, ["X", "Y"]).status == "PASS"
    with pytest.raises(ValidationError, match="must not overlap"):
        Company(id="A", capabilities=[y.capabilities[0], y.capabilities[0]])


def test_aggregate_counts_cover_every_interval_of_the_project(request_for_demo) -> None:
    request = request_for_demo
    mid = "2027-01-07T00:00:00+07:00"
    before = TimeWindow(start=request.window.start, end=mid)
    after = TimeWindow(start=mid, end=request.window.end)
    x, y, _ = request.companies
    x_staff = x.capabilities[0]
    y_staff = y.capabilities[0]
    x.capabilities.extend([x_staff.model_copy(update={"amount": 7, "window": after})])
    y.capabilities.extend([y_staff.model_copy(update={"amount": 8, "window": after})])
    x_staff.window = before
    y_staff.window = before
    result = evaluate_members(request, ["X", "Y"])
    assert result.status == "PASS"
    assert result.conditions[0].actual_minimum == 15

    y.capabilities.pop()
    result = evaluate_members(request, ["X", "Y"])
    assert result.status == "UNKNOWN"
    assert result.conditions[0].actual_minimum is None


def test_mandatory_certification_distinguishes_explicit_zero_from_missing(request_for_demo) -> None:
    request = request_for_demo
    request.rules.append(
        Rule(
            id="C-1",
            key="certificate-1",
            unit="certificate",
            minimum=1,
            scope="PER_MEMBER",
            verification_status="VERIFIED",
            evidence_ids=["rule-cert"],
        )
    )
    x = request.companies[0]
    request.rules[0].minimum = 0
    assert evaluate_members(request, ["X"]).status == "UNKNOWN"
    certificate = Capability(
        key="certificate-1",
        amount=0,
        unit="certificate",
        verification_status="VERIFIED",
        evidence_ids=["proof-no-certificate"],
    )
    x.capabilities.append(certificate)
    assert evaluate_members(request, ["X"]).status == "FAIL"
    certificate.amount = 1
    assert evaluate_members(request, ["X"]).status == "PASS"
