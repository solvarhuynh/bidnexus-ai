import json
from pathlib import Path

import pytest
from bidnexus_api.core.config import Settings
from bidnexus_api.main import create_app
from fastapi.testclient import TestClient


@pytest.fixture
def demo_client():
    with TestClient(create_app(Settings(postgres_password=None))) as client:
        yield client


def _defaults(client):
    response = client.get("/api/v1/demo")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    demo = response.json()
    assert demo["dataset"]["synthetic"] is True
    assert demo["dataset"]["generated_companies"] == 20
    assert demo["dataset"]["generated_tenders"] == 8
    return demo["defaults"]


def _solve(client, **overrides):
    response = client.post("/api/v1/demo/recalculate", json=_defaults(client) | overrides)
    assert response.status_code == 200, response.text
    return response.json()


def test_baseline_stress_and_shapley_match_independent_fixture(demo_client):
    root = Path(__file__).resolve().parents[4]
    fixture = json.loads((root / "data/synthetic/demo-cases.json").read_text(encoding="utf-8"))
    economic, _, shares, _ = fixture["cases"]
    result = _solve(demo_client, cost_deltas_vnd=economic["input"]["cost_deltas_vnd"])
    for actual, key in (("baseline", "baseline"), ("scenario", "stress")):
        expected = economic["expected"][key]
        assert result[actual]["status"] == "OPTIMAL"
        assert result[actual]["selected"] == expected["selected"]
        assert result[actual]["profit_vnd"] == expected["profit_vnd"]
        assert result[actual]["peak_staff"] == expected["staff"]
    assert result["dataset_version"] == fixture["schema_version"]
    assert result["fair_share"]["candidates_vnd"] == shares["expected"]["all_candidates_vnd"]
    assert result["fair_share"]["selected_vnd"] == shares["expected"]["selected_only_vnd"]


def test_forcing_and_locking_do_not_override_capacity(demo_client):
    result = _solve(demo_client, forced_ids=["A", "B"])
    assert result["scenario"]["status"] == "INFEASIBLE"
    assert result["scenario"]["selected"] == []
    assert result["scenario"]["profit_vnd"] is None
    assert result["simulation"]["scenario"] is None
    diagnostics = result["scenario"]["diagnostics"]
    assert {
        "code": "staff_capacity",
        "bid_ids": ["A", "B"],
        "required": 14,
        "available": 12,
    } in diagnostics
    locked = _solve(demo_client, locked_ids=["B"], staff_capacity=4)
    assert locked["scenario"]["status"] == "INFEASIBLE"
    excluded = _solve(demo_client, locked_ids=["A"], cost_deltas_vnd={"B": 70_000_000})
    assert excluded["scenario"]["selected"] == ["B", "C"]


def test_partner_withdrawal_and_reproducible_simulation(demo_client):
    first = _solve(demo_client, withdrawn_ids=["Y"], workload_bps=12_000)
    again = _solve(demo_client, withdrawn_ids=["Y"], workload_bps=12_000)
    assert [option["member_ids"] for option in first["consortium"]["options"]] == [["X", "Z"]]
    assert first["fair_share"]["selected_vnd"] == {"X": 45_000_000, "Z": 45_000_000}
    assert first["simulation"]["scenario"] is not None
    assert first["simulation"] == again["simulation"]
    assert first["scenario_id"] != again["scenario_id"]
    assert _solve(demo_client, withdrawn_ids=["Y", "Z"])["consortium"]["status"] == "INFEASIBLE"


@pytest.mark.parametrize(
    "override",
    [
        {"staff_capacity": True},
        {"staff_capacity": -1},
        {"minimum_margin_bps": 10_000},
        {"cost_deltas_vnd": {"B": -500_000_000}},
        {"forced_ids": ["A", "A"]},
        {"forced_ids": ["A"], "locked_ids": ["A"]},
        {"withdrawn_ids": ["X"]},
        {"secret": "must not be echoed"},
    ],
)
def test_incompatible_controls_are_rejected(demo_client, override):
    response = demo_client.post("/api/v1/demo/recalculate", json=_defaults(demo_client) | override)
    assert response.status_code == 422
    assert "must not be echoed" not in response.text


def test_demo_write_request_boundaries(demo_client):
    path = "/api/v1/demo/recalculate"
    response = demo_client.post(
        path, content=" " * (17 * 1024), headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 413
    assert demo_client.post(path, content="{}").status_code == 415
    assert (
        demo_client.post(
            path, json=_defaults(demo_client), headers={"Sec-Fetch-Site": "cross-site"}
        ).status_code
        == 403
    )
