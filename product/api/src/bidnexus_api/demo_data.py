import json
import os
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Literal

from bidnexus_contracts.models import BasisPoints, Contract, Provenance, TimeWindow, Vnd
from pydantic import Field, PositiveInt

DemoBidId = Literal["A", "B", "C"]
DemoPartnerId = Literal["Y", "Z"]


class FixtureBid(Contract):
    id: DemoBidId
    revenue_vnd: Vnd
    cost_vnd: Vnd
    staff: PositiveInt


class FixtureCapacity(Contract):
    amount: PositiveInt
    unit: Literal["person"]
    window: TimeWindow


class FixturePortfolio(Contract):
    capacity: FixtureCapacity
    bids: list[FixtureBid]


class FixtureCompany(Contract):
    id: Literal["X", "Y", "Z"]
    staff: PositiveInt
    similar_contracts: int = Field(ge=0)


class FixtureRequirements(Contract):
    minimum_staff: PositiveInt
    minimum_similar_contracts: PositiveInt


class FixtureConsortium(Contract):
    tender_id: Literal["D"]
    profit_if_feasible_vnd: Vnd
    requirements: FixtureRequirements
    companies: list[FixtureCompany]


class RiskPrice(Contract):
    id: Literal["high", "mid", "low"]
    price_ratio_bps: int = Field(gt=0, le=10_000)
    win_probability_bps: BasisPoints


class RiskTender(Contract):
    id: str
    budget_vnd: Vnd
    cost_vnd: Vnd
    staff: PositiveInt
    weeks: list[date] = Field(min_length=1)


class FixtureRisk(Contract):
    """Assumed tenders and one assumed price curve. Not estimated from market data."""

    staff_capacity: PositiveInt
    weeks: list[date]
    bid_cost_vnd: Vnd
    price_curve: list[RiskPrice]
    backup_cost_per_person_week_vnd: Vnd
    overflow_penalty_vnd: Vnd
    tenders: list[RiskTender]


class DemoFixture(Contract):
    schema_version: Literal[1]
    provenance: Provenance
    portfolio: FixturePortfolio
    consortium: FixtureConsortium
    risk: FixtureRisk


def _demo_directory() -> Path:
    configured = os.environ.get("BIDNEXUS_DEMO_DIR")
    if configured is not None:
        return Path(configured)
    return Path(__file__).resolve().parents[4] / "data" / "synthetic"


@lru_cache(maxsize=1)
def load_fixture() -> DemoFixture:
    raw = json.loads((_demo_directory() / "demo-cases.json").read_text(encoding="utf-8"))
    # Acceptance expectations belong to tests. The runtime validates inputs only.
    fixture = DemoFixture.model_validate({key: raw[key] for key in DemoFixture.model_fields})
    if not fixture.provenance.synthetic or fixture.provenance.seed is None:
        raise ValueError("The demo fixture must have synthetic provenance")
    if sorted(bid.id for bid in fixture.portfolio.bids) != ["A", "B", "C"]:
        raise ValueError("Unexpected demo bid IDs")
    if sorted(company.id for company in fixture.consortium.companies) != ["X", "Y", "Z"]:
        raise ValueError("Unexpected demo company IDs")
    return fixture


@lru_cache(maxsize=1)
def generated_dataset_counts() -> tuple[int, int]:
    generated = json.loads((_demo_directory() / "generated-demo.json").read_text(encoding="utf-8"))
    if generated["provenance"]["synthetic"] is not True:
        raise ValueError("Generated records must have synthetic provenance")
    return len(generated["companies"]), len(generated["tenders"])
