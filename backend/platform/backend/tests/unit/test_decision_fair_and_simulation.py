import json
from pathlib import Path

import pytest

from bidnexus.decision.fair_share import shapley_vnd
from bidnexus.decision.simulation import SimulationInput, simulate

FIXTURE = Path(__file__).resolve().parents[5] / "data/synthetic/demo-cases.json"


def test_shapley_fixed_example_efficiency_symmetry_and_selected_group() -> None:
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"][2]
    values = {
        frozenset(key if key != "empty" else ""): value
        for key, value in fixture["input"]["coalition_value_vnd"].items()
    }
    shares = shapley_vnd(["X", "Y", "Z"], values)
    assert shares == fixture["expected"]["all_candidates_vnd"]
    assert sum(shares.values()) == values[frozenset("XYZ")]
    assert shares["Y"] == shares["Z"]

    selected = fixture["input"]["selected"]
    selected_values = {group: value for group, value in values.items() if group <= set(selected)}
    assert shapley_vnd(selected, selected_values) == fixture["expected"]["selected_only_vnd"]


def test_shapley_null_player_and_rounding() -> None:
    values = {
        frozenset(group): int(set("AB") <= set(group))
        for group in ["", "A", "B", "C", "AB", "AC", "BC", "ABC"]
    }
    assert shapley_vnd(["C", "B", "A"], values) == {"A": 1, "B": 0, "C": 0}
    assert shapley_vnd(["A", "B", "C"], {group: -value for group, value in values.items()}) == {
        "A": 0,
        "B": -1,
        "C": 0,
    }
    with pytest.raises(ValueError, match="every coalition"):
        shapley_vnd(["A", "B"], {})


def test_simulation_is_seeded_and_identifies_bottleneck_and_shortage() -> None:
    request = SimulationInput(
        workload_units=100,
        staff=4,
        equipment=2,
        unit_capacity_per_person_hour=2,
        unit_capacity_per_equipment_hour=3,
        sla_hours=12,
        base_cost_vnd=1000,
        cost_per_workload_unit_vnd=10,
        shortage_penalty_per_unit_vnd=5,
        seed=9,
        cost_variation_bps=100,
        samples=50,
    )
    result = simulate(request)
    assert result == simulate(request)
    assert result.capacity_units_per_hour == 6
    assert result.estimated_hours == 17
    assert result.shortage_units == 28
    assert result.meets_sla is False
    assert 2119 <= result.min_cost_vnd <= result.median_cost_vnd <= result.max_cost_vnd <= 2161
    reduced = simulate(request.model_copy(update={"equipment": 0, "cost_variation_bps": 0}))
    assert reduced.estimated_hours is None
    assert reduced.shortage_units == 100
    assert reduced.min_cost_vnd == reduced.max_cost_vnd == 2500
