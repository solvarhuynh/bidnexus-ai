from uuid import uuid4

import pytest
from pydantic import ValidationError

from bidnexus.contracts.models import OptimizationResult, TimeWindow


def test_time_window_requires_timezone_and_order() -> None:
    with pytest.raises(ValidationError):
        TimeWindow(start="2026-12-22T10:00:00", end="2026-12-22T11:00:00+07:00")
    with pytest.raises(ValidationError):
        TimeWindow(start="2026-12-22T12:00:00+07:00", end="2026-12-22T11:00:00+07:00")


def test_optimization_validates_money_and_solver_status() -> None:
    fields = {
        "id": uuid4(),
        "tenant_id": uuid4(),
        "scenario_version_id": uuid4(),
        "solver_version": "test",
    }
    assert OptimizationResult(**fields, status="OPTIMAL", objective_vnd=0).objective_vnd == 0
    with pytest.raises(ValidationError):
        OptimizationResult(**fields, status="OPTIMAL", objective_vnd=100.0)
    with pytest.raises(ValidationError):
        OptimizationResult(**fields, status="INFEASIBLE", selected_tender_ids=[uuid4()])
