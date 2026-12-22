import json
from itertools import combinations
from pathlib import Path
from random import Random

import pytest
from pydantic import ValidationError

from bidnexus.contracts.models import TimeWindow
from bidnexus.decision.portfolio import Bid, PortfolioInput, floor_price, solve_portfolio

FIXTURE = Path(__file__).resolve().parents[3] / "data/synthetic/demo-cases.json"


def request_for_demo() -> PortfolioInput:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))["portfolio"]
    return PortfolioInput(
        bids=[
            Bid(**bid, window=data["capacity"]["window"], eligibility="PASS")
            for bid in data["bids"]
        ],
        staff_capacity=data["capacity"]["amount"],
    )


def test_cp_sat_uses_fixed_acceptance_inputs_and_solver_diagnostics() -> None:
    request = request_for_demo()
    base = solve_portfolio(request)
    assert (base.status, base.selected, base.profit_vnd, base.peak_staff) == (
        "OPTIMAL",
        ["B", "C"],
        205_000_000,
        10,
    )

    stressed = request.model_copy(deep=True)
    stressed.bids[1].cost_vnd += 70_000_000
    result = solve_portfolio(stressed)
    assert (result.status, result.selected, result.profit_vnd, result.peak_staff) == (
        "OPTIMAL",
        ["A", "C"],
        160_000_000,
        12,
    )

    forced = solve_portfolio(request.model_copy(update={"forced_ids": ["A", "B"]}))
    assert forced.status == "INFEASIBLE"
    assert forced.selected == []
    assert forced.profit_vnd is None
    assert forced.reasons == ["staff_capacity"]
    assert forced.diagnostics[0].model_dump() == {
        "code": "staff_capacity",
        "bid_ids": ["A", "B"],
        "required": 14,
        "available": 12,
    }


def test_qualification_margin_and_exclusion_are_hard_constraints() -> None:
    request = request_for_demo()
    request.bids[0].eligibility = "UNKNOWN"
    request.bids[1].cost_vnd = 490_000_000
    request.excluded_ids = ["C"]
    result = solve_portfolio(request)
    assert result.status == "OPTIMAL"
    assert result.selected == []
    assert result.profit_vnd == 0
    for bid, reason in (
        ("A", "eligibility_not_pass"),
        ("B", "minimum_margin"),
        ("C", "excluded_bid"),
    ):
        result = solve_portfolio(request.model_copy(update={"forced_ids": [bid]}))
        assert result.status == "INFEASIBLE"
        assert result.reasons == [reason]


def test_budget_equipment_conflict_and_half_open_time() -> None:
    request = request_for_demo()
    request.bids[0].equipment = 2
    request.bids[1].equipment = 3
    request.equipment_capacity = 3
    request.budget_vnd = 600_000_000
    request.bids[0].conflict_group = request.bids[1].conflict_group = "same-lot"
    request.forced_ids = ["A", "B"]
    result = solve_portfolio(request)
    assert result.status == "INFEASIBLE"
    assert set(result.reasons) == {
        "staff_capacity",
        "equipment_capacity",
        "budget_capacity",
        "bid_conflict",
    }

    end = request.bids[0].window.end
    request.bids[1].window = TimeWindow(start=end, end="2027-01-18T00:00:00+07:00")
    request.budget_vnd = None
    request.bids[1].conflict_group = None
    request.excluded_ids = ["C"]
    result = solve_portfolio(request)
    assert result.status == "OPTIMAL"
    assert result.selected == ["A", "B"]
    assert (result.peak_staff, result.peak_equipment) == (8, 3)


def test_floor_price_uses_integer_ceiling_and_validates_margin() -> None:
    assert floor_price(510_000_000, 1500) == 600_000_000
    assert floor_price(101, 1000) == 113
    assert floor_price(1, 9999) == 10_000
    with pytest.raises(ValueError):
        floor_price(100, 10_000)
    with pytest.raises(ValidationError):
        PortfolioInput(bids=[], staff_capacity=0, minimum_margin_bps=-1)
    with pytest.raises(ValidationError):
        PortfolioInput(bids=[], staff_capacity=0, forced_ids=["missing"])


def test_cp_sat_matches_independent_exhaustive_search() -> None:
    rng = Random(4)
    window = request_for_demo().bids[0].window
    for _ in range(10):
        bids = [
            Bid(
                id=str(index),
                revenue_vnd=rng.randint(75, 250),
                cost_vnd=rng.randint(30, 120),
                staff=rng.randint(1, 7),
                equipment=rng.randint(0, 5),
                window=window,
                eligibility=rng.choice(["PASS", "PASS", "UNKNOWN"]),
                conflict_group=rng.choice([None, "one-lot"]),
            )
            for index in range(6)
        ]
        request = PortfolioInput(
            bids=bids,
            staff_capacity=12,
            equipment_capacity=5,
            budget_vnd=150,
            minimum_margin_bps=1500,
            excluded_ids=["3"],
        )
        profits = [
            sum(bid.revenue_vnd - bid.cost_vnd for bid in subset)
            for size in range(len(bids) + 1)
            for subset in combinations(bids, size)
            if all(
                bid.eligibility == "PASS"
                and bid.id != "3"
                and (bid.revenue_vnd - bid.cost_vnd) * 100 >= bid.revenue_vnd * 15
                for bid in subset
            )
            and sum(bid.staff for bid in subset) <= 12
            and sum(bid.equipment for bid in subset) <= 5
            and sum(bid.cost_vnd for bid in subset) <= 150
            and sum(bid.conflict_group == "one-lot" for bid in subset) <= 1
        ]
        result = solve_portfolio(request)
        assert result.status == "OPTIMAL"
        assert result.profit_vnd == max(profits)
