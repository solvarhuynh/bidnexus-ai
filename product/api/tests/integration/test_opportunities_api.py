from collections.abc import Iterator

import pytest
from bidnexus_ai.documents import sample_tender_pdf
from bidnexus_api.core.config import Settings
from bidnexus_api.main import create_app
from fastapi.testclient import TestClient

PLAN = "/api/v1/demo/opportunities/plan"
WORKSPACE = "/api/v1/demo/workspace"


@pytest.fixture
def client(tmp_path) -> Iterator[TestClient]:
    settings = Settings(
        postgres_password=None,
        demo_public_origin=None,
        workspace_db_path=tmp_path / "workspace.sqlite3",
    )
    with TestClient(create_app(settings), base_url="http://localhost") as session:
        yield session


def plan(client: TestClient, **changes) -> dict:
    response = client.post(PLAN, json={"staff_capacity": 12, **changes})
    assert response.status_code == 200, response.text
    return response.json()


def submitted(result: dict, field: str) -> set[str]:
    return {item["id"] for item in result["tenders"] if item[field]}


def test_risk_limit_submits_more_bids_with_the_same_crew(client: TestClient) -> None:
    defaults = client.get("/api/v1/demo/opportunities/defaults").json()
    result = plan(client, **{key: defaults[key] for key in ("alpha_bps", "backup_staff")})
    assert result["synthetic"] is True
    assert len(submitted(result, "chosen_option")) > len(submitted(result, "cautious_option"))
    assert result["chosen"]["expected_profit_vnd"] > result["cautious"]["expected_profit_vnd"]
    assert result["cautious"]["overflow_probability_bps"] == 0
    assert 0 < result["chosen"]["overflow_probability_bps"] <= 500
    assert result["within_limit"] is True
    # Every cautious bid fits even when all of them are won.
    for week in result["weeks"]:
        load = sum(
            item["staff"]
            for item in result["tenders"]
            if item["cautious_option"] and week["week"] in item["weeks"]
        )
        assert load <= 12
    unchosen = [item for item in result["tenders"] if not item["chosen_option"]]
    assert all(item["excluded_reason"] for item in unchosen)


def test_backup_staff_and_tighter_risk_move_the_plan(client: TestClient) -> None:
    base = plan(client)
    backed = plan(client, backup_staff=4)
    assert backed["chosen"]["expected_backup_cost_vnd"] > 0
    assert backed["chosen"]["expected_profit_vnd"] > base["chosen"]["expected_profit_vnd"]
    strict = plan(client, alpha_bps=0)
    assert strict["chosen"]["overflow_probability_bps"] < base["chosen"]["overflow_probability_bps"]
    assert submitted(plan(client, staff_capacity=0), "chosen_option") == set()


def test_plan_is_repeatable_and_price_curve_shows_the_trade_off(client: TestClient) -> None:
    first, second = plan(client), plan(client)
    assert {**first, "elapsed_ms": 0} == {**second, "elapsed_ms": 0}
    for item in first["tenders"]:
        prices = [point["price_vnd"] for point in item["prices"]]
        chances = [point["win_probability_bps"] for point in item["prices"]]
        assert prices == sorted(prices, reverse=True)
        assert chances == sorted(chances)


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"staff_capacity": -1},
        {"staff_capacity": 12, "alpha_bps": 3001},
        {"staff_capacity": 12, "win_shift_bps": 1501},
        {"staff_capacity": 12, "scenarios": 1_000_000},
    ],
)
def test_plan_rejects_out_of_range_controls(client: TestClient, body: dict) -> None:
    response = client.post(PLAN, json=body)
    assert response.status_code == 422
    assert response.json() == {"detail": "INVALID_INPUT"}


def test_plan_body_is_size_limited_and_json_only(client: TestClient) -> None:
    oversized = client.post(
        PLAN, content=b" " * (17 * 1024), headers={"content-type": "application/json"}
    )
    assert oversized.status_code == 413
    assert client.post(PLAN, content=b"x").status_code == 415


def test_restrictive_check_flags_uploaded_clause_and_drafts_letter(client: TestClient) -> None:
    assert client.get(f"{WORKSPACE}/session").status_code == 200
    tender = client.post(
        f"{WORKSPACE}/tenders",
        files={"file": ("tender.pdf", sample_tender_pdf(20), "application/pdf")},
        params={"title": "Synthetic 20 staff", "synthetic": "true"},
    ).json()
    path = f"{WORKSPACE}/tenders/{tender['id']}/restrictive-check"
    context = {"budget_vnd": 300_000_000, "duration_weeks": 2}

    flagged = client.post(path, json={**context, "estimated_headcount": 8})
    assert flagged.status_code == 200, flagged.text
    body = flagged.json()
    personnel = next(f for f in body["flags"] if f["rule_id"] == "R01_PERSONNEL_OVER_NEED")
    assert personnel["severity"] == "high"
    assert personnel["page_number"] == 1
    assert "20" in personnel["evidence_text"]
    assert "Synthetic 20 staff" in body["draft"]
    assert body["checked_requirements"] == len(tender["requirements"])

    clear = client.post(path, json={**context, "estimated_headcount": 20}).json()
    assert clear["flags"] == [] and clear["draft"] is None
    # The check is read-only: the stored tender keeps its revision.
    stored = client.get(f"{WORKSPACE}/tenders/{tender['id']}").json()
    assert stored["revision"] == tender["revision"]


def test_restrictive_check_is_isolated_per_session(client: TestClient) -> None:
    client.get(f"{WORKSPACE}/session")
    tender = client.post(f"{WORKSPACE}/tenders/sample", params={"staff": 6}).json()
    path = f"{WORKSPACE}/tenders/{tender['id']}/restrictive-check"
    client.cookies.clear()
    context = {"budget_vnd": 1, "duration_weeks": 1}
    assert client.post(path, json=context).status_code == 401
    client.get(f"{WORKSPACE}/session")
    assert client.post(path, json=context).status_code == 404
