from random import Random
from typing import Annotated

from pydantic import Field

from bidnexus.contracts.models import BasisPoints, Contract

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
    rng = Random(request.seed)
    radius = request.cost_variation_bps
    costs = sorted(
        (nominal_cost * (10_000 + rng.randint(-radius, radius)) + 5000) // 10_000
        for _ in range(request.samples)
    )
    # For an even sample count, round the mean of the two middle VND values up.
    median_cost = (costs[(len(costs) - 1) // 2] + costs[len(costs) // 2] + 1) // 2
    return OperationEstimate(
        assumptions=request,
        capacity_units_per_hour=capacity,
        estimated_hours=hours,
        shortage_units=shortage,
        meets_sla=shortage == 0,
        min_cost_vnd=costs[0],
        median_cost_vnd=median_cost,
        max_cost_vnd=costs[-1],
        cost_distribution="uniform_integer_bps_on_nominal_cost" if radius else "fixed_cost",
    )
