import json
from pathlib import Path


def test_demo_fixture_defines_four_synthetic_acceptance_cases() -> None:
    repo = Path(__file__).resolve().parents[4]
    fixture = json.loads((repo / "data/synthetic/demo-cases.json").read_text(encoding="utf-8"))

    assert fixture["provenance"]["synthetic"] is True
    assert type(fixture["provenance"]["seed"]) is int
    assert [case["id"] for case in fixture["cases"]] == ["CASE-01", "CASE-02", "CASE-03", "CASE-04"]
    for case in fixture["cases"]:
        assert case["input"]["source"] in ("portfolio", "consortium")
        assert fixture[case["input"]["source"]]
        assert case["expected"]
