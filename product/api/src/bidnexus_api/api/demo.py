from hashlib import sha256
from typing import Literal

from bidnexus_ai.documents import sample_pdf
from bidnexus_api.demo_data import (
    FixtureCompany,
    FixtureRequirements,
    generated_dataset_counts,
    load_fixture,
)
from bidnexus_api.demo_decisions import (
    ScenarioControls,
    ScenarioResult,
    default_controls,
    demo_bids,
    recalculate,
)
from bidnexus_contracts.models import Contract
from bidnexus_decision.portfolio import Bid
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/v1/demo", tags=["Synthetic demo"])


class DatasetInfo(Contract):
    version: int
    seed: int
    synthetic: Literal[True] = True
    generated_companies: int
    generated_tenders: int


class CompanySummary(FixtureCompany):
    consent: bool


class DemoRuleSource(Contract):
    evidence_id: str
    version: Literal[1] = 1
    page_number: Literal[1] = 1
    path: Literal["/api/v1/demo/documents/sample"] = "/api/v1/demo/documents/sample"
    file_hash: str


class DemoDescription(Contract):
    dataset: DatasetInfo
    defaults: ScenarioControls
    bids: list[Bid]
    companies: list[CompanySummary]
    requirements: FixtureRequirements
    requirement_sources: list[DemoRuleSource]


@router.get("")
def describe() -> DemoDescription:
    fixture = load_fixture()
    defaults = default_controls(fixture)
    companies, tenders = generated_dataset_counts()
    sample_hash = sha256(sample_pdf()).hexdigest()
    return DemoDescription(
        dataset=DatasetInfo(
            version=fixture.schema_version,
            seed=fixture.provenance.seed or 0,
            generated_companies=companies,
            generated_tenders=tenders,
        ),
        defaults=defaults,
        bids=demo_bids(fixture, defaults),
        companies=[
            CompanySummary(**entry.model_dump(), consent=True)
            for entry in fixture.consortium.companies
        ],
        requirements=fixture.consortium.requirements,
        requirement_sources=[
            DemoRuleSource(evidence_id=f"synthetic-D:{key}", file_hash=sample_hash)
            for key in ("staff", "similar_contracts")
        ],
    )


@router.post("/recalculate")
def solve(controls: ScenarioControls) -> ScenarioResult:
    fixture = load_fixture()
    if any(
        bid.cost_vnd + controls.cost_deltas_vnd.get(bid.id, 0) < 0 for bid in fixture.portfolio.bids
    ):
        raise HTTPException(status_code=422, detail="COST_BELOW_ZERO")
    return recalculate(fixture, controls)
