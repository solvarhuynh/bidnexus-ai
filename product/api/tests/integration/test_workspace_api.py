from collections import Counter
from collections.abc import Iterator
from hashlib import sha256
from io import BytesIO
from json import dumps
from time import perf_counter
from xml.etree.ElementTree import fromstring
from zipfile import ZipFile

import pytest
from bidnexus_ai.documents import MAX_PDF_BYTES, sample_tender_pdf
from bidnexus_api.core.config import Settings
from bidnexus_api.main import create_app
from fastapi.testclient import TestClient

PREFIX = "/api/v1/demo/workspace"
TENDERS = f"{PREFIX}/tenders"
SCENARIOS = f"{PREFIX}/scenarios"
ORIGIN = "http://localhost"
ACTOR = "QA reviewer"
WEEKS = ("2026-12-28", "2027-01-04")
VERIFICATION_FIELDS = (
    "requirement_type",
    "operator",
    "threshold",
    "unit",
    "mandatory",
    "applicability",
)


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        postgres_password=None,
        demo_public_origin=None,
        workspace_db_path=tmp_path / "workspace.sqlite3",
    )


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings), base_url=ORIGIN) as session:
        start = session.get(f"{PREFIX}/session")
        assert start.status_code == 200, start.text
        assert start.json() == {"active": True}
        yield session


def pdf_file(content: bytes) -> dict[str, tuple[str, bytes, str]]:
    return {"file": ("synthetic-tender.pdf", content, "application/pdf")}


def upload(client: TestClient, pdf: bytes, title: str) -> dict:
    response = client.post(
        TENDERS,
        files=pdf_file(pdf),
        params={"title": title, "synthetic": "true"},
    )
    assert response.status_code == 201, response.text
    return response.json()


def confirm(client: TestClient, tender: dict) -> dict:
    path = f"{TENDERS}/{tender['id']}"
    for requirement in tender["requirements"]:
        response = client.post(
            f"{path}/requirements/{requirement['requirement_id']}/verify",
            json={
                "revision": tender["revision"],
                "actor": ACTOR,
                **{field: requirement[field] for field in VERIFICATION_FIELDS},
            },
        )
        assert response.status_code == 200, response.text
        tender = response.json()
    response = client.post(
        f"{path}/review",
        json={"revision": tender["revision"], "actor": ACTOR, "complete": True},
    )
    assert response.status_code == 200, response.text
    return response.json()


def tender_assumptions(tender_id: str, *, revenue_vnd: int = 80_000_000) -> dict:
    return {
        "tender_id": tender_id,
        "start_week": WEEKS[0],
        "weeks": 2,
        "workload_units": 480,
        "revenue_vnd": revenue_vnd,
        "hours_per_week": 40,
        "units_per_person_hour": 1,
        "units_per_equipment_hour": 4,
    }


def decision_input(*tenders: dict) -> dict:
    return {
        "anchor_id": "X",
        "minimum_margin_bps": 2_000,
        "companies": [
            {
                "id": "X",
                "weeks": [
                    {"week": WEEKS[0], "staff": 10, "equipment": 3},
                    {"week": WEEKS[1], "staff": 11, "equipment": 4},
                ],
                "commitments": [
                    {"contract_id": "current", "week": WEEKS[0], "staff": 2, "equipment": 1},
                    {"contract_id": "current", "week": WEEKS[1], "staff": 3, "equipment": 2},
                ],
                "similar_contracts": 1,
                "labor_rate_vnd": 100_000,
                "equipment_rate_vnd": 25_000,
                "material_rate_vnd": 2_000,
                "fixed_overhead_vnd": 500_000,
                "transportation_rate_vnd": 100_000,
            }
        ],
        "tenders": list(tenders),
    }


def calculate(client: TestClient, inputs: dict, **options) -> dict:
    response = client.post(SCENARIOS, json={"actor": ACTOR, "input": inputs, **options})
    assert response.status_code == 201, response.text
    return response.json()


def selected_constraint_violations(result: dict) -> int:
    alternatives = [
        (tender["tender_id"], alternative)
        for tender in result["tenders"]
        for alternative in tender["alternatives"]
        if alternative["id"] in result["selected"]
    ]
    staff, equipment = Counter(), Counter()
    violations = len(alternatives) - len({tender_id for tender_id, _ in alternatives})
    for _, alternative in alternatives:
        violations += alternative["eligibility"] != "PASS"
        violations += alternative["revenue_vnd"] < alternative["floor_price_vnd"]
        for row in alternative["weeks"]:
            key = (row["company_id"], row["week"])
            staff[key] += row["required_staff"]
            equipment[key] += row["required_equipment"]
    for capacity in result["capacity"]:
        key = (capacity["company_id"], capacity["week"])
        violations += staff[key] > capacity["available_staff"]
        violations += equipment[key] > capacity["available_equipment"]
    return violations


def test_verified_document_revision_changes_eligibility_and_selection(client: TestClient) -> None:
    original_pdf = sample_tender_pdf(6)
    tender = upload(client, original_pdf, "Synthetic cleaning A")
    tender_id = tender["id"]
    path = f"{TENDERS}/{tender_id}"
    inputs = decision_input(tender_assumptions(tender_id))
    assert tender["status"] == "NEEDS_VERIFICATION"
    assert tender["source"] == "synthetic_upload"
    assert tender["file_hash"] == sha256(original_pdf).hexdigest()
    assert len(tender["requirements"]) == 6
    assert tender["missing_count"] == 6
    assert [page["page_number"] for page in tender["pages"]] == [1, 2]
    for clause in tender["requirements"]:
        assert clause["verification_status"] == "UNVERIFIED"
        assert clause["evidence_text"] in tender["pages"][clause["page_number"] - 1]["text"]

    early_review = client.post(
        f"{path}/review",
        json={"revision": tender["revision"], "actor": ACTOR, "complete": True},
    )
    assert early_review.status_code == 422
    assert early_review.json()["detail"] == "MANDATORY_REVIEW_INCOMPLETE"
    unverified = calculate(client, inputs)
    assert unverified["result"]["tenders"][0]["eligibility"] == "UNKNOWN"
    assert unverified["result"]["selected_tender_ids"] == []

    verified = confirm(client, tender)
    assert verified["status"] == "READY_FOR_EVALUATION"
    assert verified["verified_count"] == 6
    assert verified["review_history"][0]["reviewed_at"]
    passed = calculate(client, inputs)
    assert passed["result"]["tenders"][0]["eligibility"] == "PASS"
    assert passed["result"]["selected_tender_ids"] == [tender_id]
    assert [row["available_staff"] for row in passed["result"]["capacity"]] == [8, 8]

    new_pdf = sample_tender_pdf(9)
    updated = client.post(
        f"{path}/documents",
        files=pdf_file(new_pdf),
        params={"revision": verified["revision"], "synthetic": "true"},
    )
    assert updated.status_code == 200, updated.text
    new_document = updated.json()
    assert new_document["id"] == tender_id
    assert new_document["document_version"] == 2
    assert new_document["file_hash"] == sha256(new_pdf).hexdigest()
    assert new_document["review_complete"] is False
    assert {entry["document_version"] for entry in new_document["document_versions"]} == {1, 2}
    assert client.get(f"{path}/documents/1/pdf").content == original_pdf
    assert client.get(f"{path}/documents/2/pdf").content == new_pdf

    revised = confirm(client, new_document)
    failed = calculate(client, inputs, scenario_id=passed["scenario_id"], parent_version=1)
    condition = next(q for q in revised["requirements"] if q["requirement_type"] == "personnel")
    assert condition["threshold"] == 9
    assert condition["page_number"] == 1
    result = failed["result"]
    assert result["selected_tender_ids"] == []
    assert result["tenders"][0]["eligibility"] == "FAIL"
    evaluated = result["tenders"][0]["alternatives"][0]["conditions"]
    staff = next(
        item for item in evaluated if item["requirement_id"] == condition["requirement_id"]
    )
    assert staff["status"] == "FAIL"
    assert staff["page_number"] == 1
    assert staff["evidence_text"] == "Personnel: at least 9 staff, aggregate."
    assert failed["comparison"]["changed_inputs"] == ["requirements"]
    assert client.get(f"{SCENARIOS}/{passed['scenario_id']}/1").json() == passed

    forced = calculate(client, {**inputs, "forced_ids": [tender_id]})
    assert forced["result"]["status"] == "INFEASIBLE"
    assert forced["result"]["selected_tender_ids"] == []


def test_workload_changes_portfolio_approval_export_and_restart(
    client: TestClient,
    settings: Settings,
) -> None:
    pdf = sample_tender_pdf()
    started = perf_counter()
    uploaded = [upload(client, pdf, f"Synthetic cleaning {suffix}") for suffix in ("A", "B")]
    upload_seconds = perf_counter() - started
    first, second = (confirm(client, tender) for tender in uploaded)
    a, b = first["id"], second["id"]
    a_input = tender_assumptions(a)
    b_input = tender_assumptions(b, revenue_vnd=77_000_000)
    baseline = calculate(client, decision_input(a_input, b_input))
    path = f"{SCENARIOS}/{baseline['scenario_id']}"
    assert baseline["result"]["status"] == "OPTIMAL"
    assert baseline["result"]["selected_tender_ids"] == [a]
    # 480 labor hours, 160 equipment hours, 480 material units and two trips.
    base_cost = 48_000_000 + 4_000_000 + 960_000 + 200_000 + 500_000
    assert baseline["result"]["cost_vnd"] == base_cost
    assert baseline["result"]["profit_vnd"] == 80_000_000 - base_cost
    assert baseline["result"]["floor_prices_vnd"][f"{a}:independent"] == 67_075_000
    submitted_base = client.post(f"{path}/1/approval", json={"actor": ACTOR, "action": "SUBMIT"})
    assert submitted_base.status_code == 200, submitted_base.text
    approved_base = client.post(f"{path}/1/approval", json={"actor": ACTOR, "action": "APPROVE"})
    assert approved_base.status_code == 200, approved_base.text
    assert approved_base.json()["status"] == "APPROVED"

    changed = calculate(
        client,
        decision_input({**a_input, "workload_units": 640}, b_input),
        scenario_id=baseline["scenario_id"],
        parent_version=1,
    )
    assert changed["version"] == 2
    assert changed["parent_version"] == 1
    assert changed["comparison"]["changed_inputs"] == ["tenders"]
    assert changed["result"]["selected_tender_ids"] == [b]
    a_decision = next(item for item in changed["result"]["tenders"] if item["tender_id"] == a)
    alternative = a_decision["alternatives"][0]
    assert [week["required_staff"] for week in alternative["weeks"]] == [8, 8]
    assert alternative["cost_vnd"] == 64_000_000 + 4_000_000 + 1_280_000 + 200_000 + 500_000
    assert alternative["floor_price_vnd"] == 87_475_000
    assert a_decision["eligibility"] == "PASS"
    assert a_decision["selection_reason"] == "minimum_margin"
    assert changed["result"]["profit_vnd"] == 77_000_000 - base_cost

    assert client.get(f"{path}/2/export").status_code == 409
    approval = f"{path}/2/approval"
    invalid = client.post(approval, json={"actor": "QA manager", "action": "APPROVE"})
    assert invalid.status_code == 409
    submitted = client.post(approval, json={"actor": ACTOR, "action": "SUBMIT"})
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["status"] == "PENDING_APPROVAL"
    approved = client.post(approval, json={"actor": "QA manager", "action": "APPROVE"})
    assert approved.status_code == 200, approved.text
    approved_snapshot = approved.json()
    assert approved_snapshot["status"] == "APPROVED"
    assert approved_snapshot["result"] == changed["result"]
    assert [event["actor"] for event in approved_snapshot["approval_history"]] == [
        ACTOR,
        "QA manager",
    ]

    restored = client.post(f"{path}/1/undo", json={"actor": ACTOR, "head_version": 2})
    assert restored.status_code == 201, restored.text
    version = restored.json()
    assert version["version"] == 3
    assert version["parent_version"] == 2
    assert version["restored_from_version"] == 1
    assert version["status"] == "DRAFT"
    assert version["approval_history"] == []
    assert version["result"] == baseline["result"]
    assert client.get(f"{path}/3/export").status_code == 409
    assert client.get(f"{path}/1").json() == approved_base.json()

    with TestClient(create_app(settings), base_url=ORIGIN, cookies=client.cookies) as restarted:
        assert restarted.get(f"{TENDERS}/{a}").json() == first
        versions = restarted.get(path)
        assert versions.status_code == 200, versions.text
        assert [item["version"] for item in versions.json()] == [3, 2, 1]
        assert restarted.get(f"{path}/2").json() == approved_snapshot
        docx = restarted.get(f"{path}/2/export")
    assert docx.status_code == 200, docx.text
    assert docx.headers["content-disposition"].endswith('-v2.docx"')
    with ZipFile(BytesIO(docx.content)) as archive:
        xml = fromstring(archive.read("word/document.xml"))
    lines = [node.text for node in xml.findall(".//{*}t")]
    assert f"Kịch bản {baseline['scenario_id']} · Phiên bản 2" in lines
    assert "Synthetic cleaning B" in lines
    assert "Trang 1 · Personnel: at least 6 staff, aggregate." in lines
    assert "Lợi nhuận nội bộ có điều kiện 23,340,000 VND" in lines
    assert "Lý do · Phương án nằm trong danh mục đã tính" in lines
    assert "Lý do · Doanh thu dưới giá sàn ở các phương án đạt điều kiện" in lines
    violations = sum(selected_constraint_violations(case["result"]) for case in (baseline, changed))
    assert violations == 0
    print(
        dumps(
            {
                "source": "synthetic_workspace_api_test",
                "documents": len(uploaded),
                "pdf_processing_ms": [tender["processing_ms"] for tender in uploaded],
                "sequential_uploads_per_second": round(len(uploaded) / upload_seconds, 3),
                "calculation_ms": baseline["processing_ms"],
                "recalculation_ms": changed["processing_ms"],
                "optimisation_ms": [
                    case["result"]["optimisation_ms"] for case in (baseline, changed)
                ],
                "checked_constraint_violations": violations,
                "workload_units": [a_input["workload_units"], 640],
                "floor_price_vnd": [
                    baseline["result"]["floor_prices_vnd"][f"{a}:independent"],
                    alternative["floor_price_vnd"],
                ],
                "human_verification": "NOT MEASURED",
                "real_corpus_recall_extraction_and_citation": "NOT MEASURED",
            }
        )
    )


def test_consortium_competes_with_independent_tender_after_withdrawal(client: TestClient) -> None:
    independent = confirm(client, upload(client, sample_tender_pdf(6), "Independent A"))
    joint = confirm(client, upload(client, sample_tender_pdf(12), "Joint tender D"))
    a, d = independent["id"], joint["id"]
    consortia = [
        {
            "id": f"X{partner}",
            "members": [
                {"company_id": "X", "workload_bps": workload, "revenue_bps": revenue},
                {
                    "company_id": partner,
                    "workload_bps": 10_000 - workload,
                    "revenue_bps": 10_000 - revenue,
                },
            ],
        }
        for partner, workload, revenue in [("Y", 5000, 5000), ("Z", 6000, 4500)]
    ]
    inputs = decision_input(
        tender_assumptions(a),
        tender_assumptions(d, revenue_vnd=180_000_000) | {"consortia": consortia},
    )
    for partner, staff in [("Y", 8), ("Z", 7)]:
        inputs["companies"].append(
            {
                "id": partner,
                "weeks": [{"week": week, "staff": staff, "equipment": 2} for week in WEEKS],
                "similar_contracts": 0,
                "labor_rate_vnd": 100_000,
                "equipment_rate_vnd": 25_000,
                "material_rate_vnd": 2_000,
                "consent": {
                    "recipient": "X",
                    "shared_fields": [
                        "staff",
                        "equipment",
                        "cost",
                        "work_share",
                        "similar_contracts",
                    ],
                    "window": {"start": "2026-01-01T00:00:00Z", "end": "2099-01-01T00:00:00Z"},
                },
            }
        )

    baseline = calculate(client, inputs)
    a_result, d_result = baseline["result"]["tenders"]
    assert a_result["eligibility"] == "PASS"
    assert a_result["selection_reason"] == "portfolio_tradeoff"
    options = {option["id"]: option for option in d_result["alternatives"]}
    assert options[f"{d}:independent"]["eligibility"] == "FAIL"
    assert options[f"{d}:XY"]["eligibility"] == "PASS"
    assert options[f"{d}:XZ"]["eligibility"] == "PASS"
    assert baseline["result"]["selected"] == [f"{d}:XY"]
    assert baseline["result"]["profit_vnd"] == 62_820_000

    updated = calculate(
        client,
        inputs | {"withdrawn_ids": ["Y"]},
        scenario_id=baseline["scenario_id"],
        parent_version=1,
    )
    result = updated["result"]
    changed_options = {option["id"]: option for option in result["tenders"][1]["alternatives"]}
    assert changed_options[f"{d}:XY"]["reasons"] == ["member_withdrawn"]
    assert result["selected"] == [f"{d}:XZ"]
    assert result["selected_tender_ids"] == [d]
    assert result["profit_vnd"] == 41_724_000
    x_weeks = [row for row in changed_options[f"{d}:XZ"]["weeks"] if row["company_id"] == "X"]
    assert [row["required_staff"] for row in x_weeks] == [5, 5]
    assert all(row["staff_shortage"] == row["equipment_shortage"] == 0 for row in x_weeks)

    unavailable = calculate(client, inputs | {"withdrawn_ids": ["Y", "Z"], "forced_ids": [d]})
    assert unavailable["result"]["status"] == "INFEASIBLE"
    assert unavailable["result"]["selected"] == []


def test_what_if_threshold_preserves_verified_source(client: TestClient) -> None:
    tender = confirm(client, upload(client, sample_tender_pdf(), "Synthetic review"))
    tender_id = tender["id"]
    original = next(
        item for item in tender["requirements"] if item["requirement_type"] == "personnel"
    )
    assumption = {
        "tender_id": tender_id,
        "requirement_id": original["requirement_id"],
        "threshold": 9,
    }
    inputs = decision_input(tender_assumptions(tender_id))
    snapshot = calculate(client, inputs, what_if=[assumption])
    assert snapshot["what_if"] == [assumption]
    assert original in snapshot["requirements"][0]["requirements"]
    assert snapshot["result"]["tenders"][0]["eligibility"] == "FAIL"
    assert snapshot["result"]["selected_tender_ids"] == []
    assert client.get(f"{TENDERS}/{tender_id}").json() == tender


def test_workspace_isolation_and_write_boundaries(client: TestClient, settings: Settings) -> None:
    pdf = sample_tender_pdf()
    tender = upload(client, pdf, "Private synthetic tender")
    tender_path = f"{TENDERS}/{tender['id']}"
    inputs = decision_input(tender_assumptions(tender["id"]))
    scenario = calculate(client, inputs)
    scenario_path = f"{SCENARIOS}/{scenario['scenario_id']}/1"
    with TestClient(create_app(settings), base_url=ORIGIN) as another:
        assert another.get(tender_path).status_code == 401
        assert another.get(f"{PREFIX}/session").status_code == 200
        assert another.get(TENDERS).json() == []
        assert another.get(SCENARIOS).json() == []
        assert another.get(tender_path).status_code == 404
        assert another.get(f"{tender_path}/documents/1/pdf").status_code == 404
        assert another.get(scenario_path).status_code == 404
        assert another.post(SCENARIOS, json={"actor": ACTOR, "input": inputs}).status_code == 404

    cross_origin = client.post(
        TENDERS,
        files=pdf_file(pdf),
        headers={"Origin": "https://outside.example"},
    )
    assert cross_origin.status_code == 403
    assert cross_origin.json()["detail"] == "ORIGIN_FORBIDDEN"
    oversized = client.post(TENDERS, files=pdf_file(b"x" * (MAX_PDF_BYTES + 1)))
    assert oversized.status_code == 413
    stale = client.post(
        f"{tender_path}/documents",
        files=pdf_file(sample_tender_pdf(9)),
        params={"revision": tender["revision"] + 1, "synthetic": "true"},
    )
    assert stale.status_code == 409
    assert stale.json()["detail"] == "TENDER_REVISION_CONFLICT"
    assert client.get(f"{tender_path}/documents/2/pdf").status_code == 404
    assert client.get(tender_path).json() == tender
    assert [row["id"] for row in client.get(TENDERS).json()] == [tender["id"]]


def test_public_demo_does_not_open_workspace_storage(settings: Settings) -> None:
    public = settings.model_copy(update={"demo_public_origin": "https://demo.example"})
    with TestClient(create_app(public), base_url=ORIGIN) as client:
        response = client.get(f"{PREFIX}/session")
        assert response.status_code == 404
        assert response.json()["detail"] == "WORKSPACE_LOCAL_ONLY"
    assert not settings.workspace_db_path.exists()
