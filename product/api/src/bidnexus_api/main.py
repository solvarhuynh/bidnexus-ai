from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import URL, create_engine
from sqlalchemy.exc import SQLAlchemyError

from bidnexus_api.api.demo import router as demo_router
from bidnexus_api.api.demo_boundary import DemoBoundary
from bidnexus_api.api.documents import router as documents_router
from bidnexus_api.api.opportunities import router as opportunities_router
from bidnexus_api.api.opportunities import workspace_router as restrictive_router
from bidnexus_api.api.scenarios import router as scenarios_router
from bidnexus_api.api.status import router
from bidnexus_api.api.tenders import router as tenders_router
from bidnexus_api.core.config import Settings
from bidnexus_api.infrastructure.database.connection import create_database_engine
from bidnexus_api.workspace_store import WorkspaceDatabase


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings if settings is not None else Settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        url = settings.database_url()
        engine = create_database_engine(url) if url is not None else None
        application.state.database_engine = engine
        workspace_engine = engine
        if settings.demo_public_origin is None and workspace_engine is None:
            path = settings.workspace_db_path.resolve()
            path.parent.mkdir(parents=True, exist_ok=True)
            workspace_engine = create_engine(URL.create("sqlite", database=str(path)))
        application.state.workspace_database = (
            WorkspaceDatabase(workspace_engine)
            if workspace_engine is not None and settings.demo_public_origin is None else None
        )
        try:
            yield
        finally:
            if engine is not None:
                engine.dispose()
            if workspace_engine is not None and workspace_engine is not engine:
                workspace_engine.dispose()

    application = FastAPI(title="BidNexus AI", version="0.1.0", lifespan=lifespan)
    application.add_middleware(DemoBoundary, public_origin=settings.demo_public_origin)

    @application.exception_handler(RequestValidationError)
    async def invalid_request(_request: Request, _exc: RequestValidationError) -> JSONResponse:
        return JSONResponse({"detail": "INVALID_INPUT"}, status_code=422)

    @application.exception_handler(SQLAlchemyError)
    async def database_unavailable(_request: Request, _exc: SQLAlchemyError) -> JSONResponse:
        return JSONResponse({"detail": "WORKSPACE_STORAGE_UNAVAILABLE"}, status_code=503)

    application.include_router(router)
    application.include_router(demo_router)
    application.include_router(documents_router)
    application.include_router(opportunities_router)
    application.include_router(restrictive_router)
    application.include_router(scenarios_router)
    application.include_router(tenders_router)
    return application


app = create_app()
