from random import Random
from typing import Annotated

from bidnexus_contracts.models import BasisPoints, Contract
from pydantic import Field

Units = Annotated[int, Field(strict=True, ge=0, le=10**7)]
PositiveUnits = Annotated[int, Field(strict=True, ge=1, le=10**7)]
Cost = Annotated[int, Field(strict=True, ge=0, le=10**14)]


class SimulationInput(Contract):
    workload_units: Units
    staff: Units
    equipment: Units
    unit_capacity_per_person_hour: PositiveUnits
    unit_capacity_per_equipment_hour: Units
    sla_hours: PositiveUnits
    base_cost_vnd: Cost
    cost_per_workload_unit_vnd: Cost
    shortage_penalty_per_unit_vnd: Cost = 0
    seed: Annotated[int, Field(strict=True, ge=0, le=2**32 - 1)] = 0
    cost_variation_bps: BasisPoints = 0
    samples: Annotated[int, Field(strict=True, ge=1, le=2000)] = 1


class OperationEstimate(Contract):
    model_version: str = "capacity-v1"
    assumptions: SimulationInput
    capacity_units_per_hour: int
    estimated_hours: int | None
    shortage_units: int
    meets_sla: bool
    min_cost_vnd: int
    median_cost_vnd: int
    max_cost_vnd: int
    cost_distribution: str


class CostRisk(Contract):
    seed: int
    cost_variation_bps: int
    samples: int
    distribution: str
    p10_vnd: int
    p50_vnd: int
    p90_vnd: int


def _sample_costs(cost: int, seed: int, radius: int, samples: int) -> list[int]:
    rng = Random(seed)
    return sorted(
        (cost * (10_000 + rng.randint(-radius, radius)) + 5000) // 10_000
        for _ in range(samples)
    )


def _median(costs: list[int]) -> int:
    return (costs[(len(costs) - 1) // 2] + costs[len(costs) // 2] + 1) // 2


def _distribution(radius: int) -> str:
    return "uniform_integer_bps_on_nominal_cost" if radius else "fixed_cost"


def estimate_cost_risk(cost: int, seed: int, radius: int, samples: int) -> CostRisk:
    costs = _sample_costs(cost, seed, radius, samples)
    return CostRisk(
        seed=seed,
        samples=samples,
        cost_variation_bps=radius,
        distribution=_distribution(radius),
        p10_vnd=costs[(len(costs) + 9) // 10 - 1],
        p50_vnd=_median(costs),
        p90_vnd=costs[(len(costs) * 9 + 9) // 10 - 1],
    )


def simulate(request: SimulationInput) -> OperationEstimate:
    """Estimate capacity and sample a bounded cost fluctuation for this assumption set."""
    capacity = request.staff * request.unit_capacity_per_person_hour
    if request.unit_capacity_per_equipment_hour:
        capacity = min(capacity, request.equipment * request.unit_capacity_per_equipment_hour)
    hours = None
    if request.workload_units == 0:
        hours = 0
    elif capacity:
        hours = (request.workload_units + capacity - 1) // capacity
    shortage = max(0, request.workload_units - capacity * request.sla_hours)

    nominal_cost = (
        request.base_cost_vnd
        + request.workload_units * request.cost_per_workload_unit_vnd
        + shortage * request.shortage_penalty_per_unit_vnd
    )
    radius = request.cost_variation_bps
    costs = _sample_costs(nominal_cost, request.seed, radius, request.samples)
    return OperationEstimate(
        assumptions=request,
        capacity_units_per_hour=capacity,
        estimated_hours=hours,
        shortage_units=shortage,
        meets_sla=shortage == 0,
        min_cost_vnd=costs[0],
        median_cost_vnd=_median(costs),
        max_cost_vnd=costs[-1],
        cost_distribution=_distribution(radius),
    )
