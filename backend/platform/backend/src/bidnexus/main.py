from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from bidnexus.api.demo import router as demo_router
from bidnexus.api.demo_boundary import DemoBoundary
from bidnexus.api.documents import router as documents_router
from bidnexus.api.status import router
from bidnexus.core.config import Settings
from bidnexus.infrastructure.database.connection import create_database_engine


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings if settings is not None else Settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        url = settings.database_url()
        engine = create_database_engine(url) if url is not None else None
        application.state.database_engine = engine
        try:
            yield
        finally:
            if engine is not None:
                engine.dispose()

    application = FastAPI(title="BidNexus AI", version="0.1.0", lifespan=lifespan)
    application.add_middleware(DemoBoundary, public_origin=settings.demo_public_origin)

    @application.exception_handler(RequestValidationError)
    async def invalid_request(_request: Request, _exc: RequestValidationError) -> JSONResponse:
        return JSONResponse({"detail": "INVALID_INPUT"}, status_code=422)

    application.include_router(router)
    application.include_router(demo_router)
    application.include_router(documents_router)
    return application


app = create_app()
