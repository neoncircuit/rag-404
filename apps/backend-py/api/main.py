"""
Assembles the web API.
"""

import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException

from api.compare import create_compare_router
from api.document_types import create_document_types_router
from api.documents import create_documents_router
from api.errors import http_error_handler, invalid_request_handler
from api.evals import create_evals_router
from api.guard import OriginGuard
from api.jobs import JobLock
from api.library import create_library_router
from api.page import add_page, page_policy
from api.routes import create_router
from api.services import PipelineServices
from api.settings import WebSettings, load_web_settings
from config import PROJECT_ROOT, resolve_path

PAGE_FOLDER = PROJECT_ROOT / "apps" / "frontend-ts" / "out"
EVALS_FOLDER = resolve_path("data/outputs/eval")  # Where scripts/run_eval.py writes

# FastAPI can export request data when certain environment variables are set
TELEMETRY_OFF = {
    "tracing": False,
    "metrics": False,
    "logs": False,
    "operation_spans": False,
    "auto_configure": False,
}


def create_app(
    settings: WebSettings,
    services: PipelineServices,
    page_folder: Path = PAGE_FOLDER,
    evals_folder: Path = EVALS_FOLDER,
) -> FastAPI:
    """
    Create the application. It loads the models in the background once the server starts.

    Args:
        settings: Accepted hosts and origins.
        services: Gives access to the pipeline.
        page_folder: Folder of the built page.
        evals_folder: Folder of the evaluation results.

    Returns:
        Application ready to serve.
    """

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        stopped = threading.Event()
        threading.Thread(target=services.warm_up, args=(stopped,), name="warm-up", daemon=True).start()
        yield
        stopped.set()

    # The documentation pages load scripts from an outside server
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, telemetry=TELEMETRY_OFF, lifespan=lifespan)
    lock = JobLock()
    app.include_router(create_router(services, lock, settings))
    app.include_router(create_documents_router(services, lock, settings))
    app.include_router(create_document_types_router(services, lock))
    app.include_router(create_library_router(services, lock))
    app.include_router(create_compare_router(services, lock, settings))
    app.include_router(create_evals_router(evals_folder))
    add_page(app, page_folder)
    app.add_middleware(OriginGuard, settings=settings, policy=page_policy(page_folder))
    app.add_exception_handler(RequestValidationError, invalid_request_handler)
    app.add_exception_handler(HTTPException, http_error_handler)
    return app


def create_dev_app() -> FastAPI:
    """
    Create the application for uvicorn's reloading development server.

    Returns:
        Application that accepts the live page's origins.
    """
    return create_app(load_web_settings(dev=True), PipelineServices())
