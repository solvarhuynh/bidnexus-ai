from typing import Literal

from bidnexus_api.infrastructure.database.connection import check_database
from fastapi import APIRouter, Request, Response
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

router = APIRouter()


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


class ReadinessResponse(BaseModel):
    status: Literal["ready", "not_ready"]
    database: Literal["ok", "not_configured", "unavailable"]


@router.get("/health")
def health() -> HealthResponse:
    return HealthResponse()


@router.get("/ready", responses={503: {"model": ReadinessResponse}})
def ready(request: Request, response: Response) -> ReadinessResponse:
    engine = request.app.state.database_engine
    if engine is None:
        response.status_code = 503
        return ReadinessResponse(status="not_ready", database="not_configured")

    try:
        check_database(engine)
    except SQLAlchemyError:
        response.status_code = 503
        return ReadinessResponse(status="not_ready", database="unavailable")

    return ReadinessResponse(status="ready", database="ok")
