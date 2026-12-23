import json
from pathlib import Path

import pytest
from bidnexus_decision.overbooking import (
    BackupCapacity,
    Opportunity,
    OverbookingInput,
    PriceOption,
    evaluate_selection,
    sample_draws,
    solve_overbooking,
)
from pydantic import ValidationError

FIXTURE = Path(__file__).resolve().parents[2] / "data/synthetic/demo-cases.json"
STAFF = "anchor:2027-01-04:staff"


def demo_request(**update: object) -> OverbookingInput:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))["portfolio"]
    return OverbookingInput(
        opportunities=[
            Opportunity(
                id=bid["id"],
                cost_vnd=bid["cost_vnd"],
                resource_demands={STAFF: bid["staff"]},
                eligibility="PASS",
                options=[
                    PriceOption(
                        id="base", revenue_vnd=bid["revenue_vnd"], win_probability_bps=10_000
                    )
                ],
            )
            for bid in data["bids"]
        ],
        resource_limits={STAFF: data["capacity"]["amount"]},
        **update,
    )


def identical_request(alpha_bps: int, **update: object) -> OverbookingInput:
    return OverbookingInput(
        opportunities=[
            Opportunity(
                id=f"T{index}",
                cost_vnd=240_000_000,
                resource_demands={STAFF: 4},
                eligibility="PASS",
                options=[
                    PriceOption(id="base", revenue_vnd=300_000_000, win_probability_bps=3000)
                ],
            )
            for index in range(7)
        ],
        resource_limits={STAFF: 12},
        alpha_bps=alpha_bps,
        **update,
    )


def chosen_map(result) -> dict[str, str]:
    return {row.opportunity_id: row.option_id for row in result.selected}


@pytest.mark.parametrize("alpha_bps", [0, 500])
def test_certain_wins_reproduce_the_abc_fixture(alpha_bps: int) -> None:
    result = solve_overbooking(demo_request(alpha_bps=alpha_bps))
    assert result.status == "OPTIMAL"
    assert [row.opportunity_id for row in result.selected] == ["B", "C"]
    assert result.distinct_scenarios == 1
    assert result.metrics is not None
    metrics = result.metrics
    assert metrics.expected_profit_vnd == 205_000_000
    assert (metrics.profit_p10_vnd, metrics.profit_p50_vnd, metrics.profit_p90_vnd) == (
        205_000_000,
        205_000_000,
        205_000_000,
    )
    assert metrics.overflow_scenarios == 0
    assert result.excluded == {"A": "capacity_risk"}


def test_overbooking_submits_more_than_capacity_within_alpha() -> None:
    strict = solve_overbooking(identical_request(0, scenarios=2000, seed=7))
    assert strict.status == "OPTIMAL"
    assert len(strict.selected) <= 3
    assert strict.metrics is not None and strict.metrics.overflow_scenarios == 0

    relaxed = solve_overbooking(identical_request(500, scenarios=2000, seed=7))
    assert relaxed.status in {"OPTIMAL", "FEASIBLE"}
    assert len(relaxed.selected) > 3
    assert relaxed.metrics is not None
    assert relaxed.metrics.overflow_scenarios <= relaxed.max_overflow_scenarios == 100
    assert relaxed.metrics.overflow_probability_bps <= 500
    assert relaxed.metrics.expected_profit_vnd > strict.metrics.expected_profit_vnd

    # Out of sample: the same choice on fresh scenarios still overflows at most 5% of the time.
    assert relaxed.validation is not None
    assert relaxed.validation.overflow_probability_bps <= 500
    assert "validation_overflow_above_alpha" not in relaxed.reasons
    fresh = evaluate_selection(
        identical_request(500), chosen_map(relaxed), seed=99, scenarios=20_000
    )
    assert fresh.overflow_probability_bps <= 500


def test_too_few_scenarios_overfit_and_validation_flags_it() -> None:
    # On this seed the in-sample 5% budget admits six bids (binomial overflow is 7.0%). The
    # held-out draws show it, so the decision carries a warning instead of hiding it.
    result = solve_overbooking(identical_request(500, scenarios=200, seed=2))
    assert result.metrics is not None and result.metrics.overflow_probability_bps <= 500
    assert len(result.selected) == 6
    assert result.validation is not None
    assert result.validation.overflow_probability_bps > 500
    assert result.reasons == ["validation_overflow_above_alpha"]


def test_same_seed_gives_identical_decision() -> None:
    request = identical_request(500, scenarios=300, seed=11)
    first = solve_overbooking(request).model_dump(exclude={"elapsed_ms"})
    second = solve_overbooking(request).model_dump(exclude={"elapsed_ms"})
    assert first == second
    assert sample_draws(request.opportunities, 5, 11) == sample_draws(request.opportunities, 5, 11)
    assert sample_draws(request.opportunities, 5, 11) != sample_draws(request.opportunities, 5, 12)
    # Each opportunity owns its stream, so dropping one leaves the others' scenarios unchanged.
    reduced = sample_draws(request.opportunities[1:], 5, 11)
    full = sample_draws(request.opportunities, 5, 11)
    assert [row[1:] for row in full] == reduced


def test_lower_price_with_higher_win_probability_is_chosen_when_worth_more() -> None:
    def request(low_p: int, **update: object) -> OverbookingInput:
        return OverbookingInput(
            opportunities=[
                Opportunity(
                    id="P",
                    cost_vnd=300_000_000,
                    resource_demands={STAFF: 4},
                    eligibility="PASS",
                    options=[
                        PriceOption(id="high", revenue_vnd=500_000_000, win_probability_bps=2000),
                        PriceOption(id="low", revenue_vnd=400_000_000, win_probability_bps=low_p),
                    ],
                )
            ],
            resource_limits={STAFF: 12},
            scenarios=1000,
            seed=3,
            **update,
        )

    # 20% x 200M = 40M versus 60% x 100M = 60M: the lower price wins.
    assert chosen_map(solve_overbooking(request(6000))) == {"P": "low"}
    # 20% x 200M = 40M versus 25% x 100M = 25M: keep the high price.
    assert chosen_map(solve_overbooking(request(2500))) == {"P": "high"}
    # A 30% margin floor (ceil(300M / 0.7) = 428.6M) rules out the low price.
    guarded = solve_overbooking(request(6000, minimum_margin_bps=3000))
    assert chosen_map(guarded) == {"P": "high"}
    assert guarded.floor_prices_vnd == {"P": 428_571_429}


def test_backup_capacity_admits_more_bids_at_a_cost() -> None:
    def request(**update: object) -> OverbookingInput:
        return OverbookingInput(
            opportunities=[
                Opportunity(
                    id=name,
                    cost_vnd=200_000_000,
                    resource_demands={STAFF: 6},
                    eligibility="PASS",
                    options=[
                        PriceOption(id="base", revenue_vnd=300_000_000, win_probability_bps=10_000)
                    ],
                )
                for name in ("A", "B", "C")
            ],
            resource_limits={STAFF: 12},
            alpha_bps=0,
            **update,
        )

    plain = solve_overbooking(request())
    assert len(plain.selected) == 2
    assert plain.metrics is not None and plain.metrics.expected_profit_vnd == 200_000_000

    cheap = solve_overbooking(
        request(backup={STAFF: BackupCapacity(units=6, cost_per_unit_vnd=5_000_000)})
    )
    assert cheap.status == "OPTIMAL"
    assert len(cheap.selected) == 3
    assert cheap.metrics is not None
    assert cheap.metrics.expected_profit_vnd == 270_000_000
    assert cheap.metrics.expected_backup_units_by_key == {STAFF: 6.0}
    assert cheap.metrics.expected_backup_cost_vnd == 30_000_000
    assert cheap.metrics.overflow_scenarios == 0

    # 6 standby staff at 20M each (120M) cost more than the third bid earns (100M).
    dear = solve_overbooking(
        request(backup={STAFF: BackupCapacity(units=6, cost_per_unit_vnd=20_000_000)})
    )
    assert len(dear.selected) == 2
    assert dear.metrics is not None and dear.metrics.expected_backup_cost_vnd == 0


def test_exclusion_reasons_and_input_validation() -> None:
    request = demo_request()
    request.opportunities[0].eligibility = "UNKNOWN"
    request.opportunities[1].options[0].revenue_vnd = 320_000_000
    request.minimum_margin_bps = 1000
    request.opportunities[2].options[0].win_probability_bps = 0
    result = solve_overbooking(request)
    assert result.status == "OPTIMAL"
    assert result.selected == []
    assert result.reasons == ["no_bids_selected"]
    assert result.excluded == {
        "A": "eligibility_not_pass",
        "B": "minimum_margin",
        "C": "non_positive_expected_profit",
    }

    with pytest.raises(ValidationError):
        OverbookingInput(
            opportunities=demo_request().opportunities, resource_limits={"other": 1}
        )
    with pytest.raises(ValidationError):
        OverbookingInput(
            opportunities=[],
            resource_limits={STAFF: 1},
            backup={"other": BackupCapacity(units=1, cost_per_unit_vnd=1)},
        )
    with pytest.raises(ValidationError):
        OverbookingInput(opportunities=[], resource_limits={}, alpha_bps=10_001)
    with pytest.raises(ValidationError):
        OverbookingInput(opportunities=[], resource_limits={}, scenarios=2001)
    with pytest.raises(ValidationError):
        Opportunity(
            id="D",
            cost_vnd=1,
            options=[
                PriceOption(id="x", revenue_vnd=2, win_probability_bps=1),
                PriceOption(id="x", revenue_vnd=3, win_probability_bps=1),
            ],
        )
