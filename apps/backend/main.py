"""
Assembles the web API.
"""

import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException

from apps.backend.errors import http_error_handler, invalid_request_handler
from apps.backend.guard import OriginGuard
from apps.backend.jobs import JobLock
from apps.backend.routes import create_router
from apps.backend.services import PipelineServices
from apps.backend.settings import WebSettings

# FastAPI can export request data when certain environment variables are set
TELEMETRY_OFF = {
    "tracing": False,
    "metrics": False,
    "logs": False,
    "operation_spans": False,
    "auto_configure": False,
}


def create_app(settings: WebSettings, services: PipelineServices) -> FastAPI:
    """
    Create the application. It loads the models in the background once the server starts.

    Args:
        settings: Accepted hosts and origins.
        services: Gives access to the pipeline.

    Returns:
        Application ready to serve.
    """

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        threading.Thread(target=services.warm_up, name="warm-up", daemon=True).start()
        yield

    # The documentation pages load scripts from an outside server
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, telemetry=TELEMETRY_OFF, lifespan=lifespan)
    app.include_router(create_router(services, JobLock()))
    app.add_middleware(OriginGuard, settings=settings)
    app.add_exception_handler(RequestValidationError, invalid_request_handler)
    app.add_exception_handler(HTTPException, http_error_handler)
    return app
