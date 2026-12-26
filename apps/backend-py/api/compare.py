"""
Endpoints that answer one question as the evaluated setups ``basic`` and ``full``.
"""

from typing import Annotated

from fastapi import APIRouter, Header, Request
from fastapi.responses import JSONResponse, Response

from api.answers import start_answer
from api.documents import store_upload
from api.errors import error_body
from api.jobs import JobLock
from api.schemas import CompareRequest
from api.services import PipelineServices
from api.settings import WebSettings
from src.eval.run_config import CONFIGURATIONS
from src.rag.answer_stream import AnswerStream
from src.rag.pipeline import RAGPipeline


def create_compare_router(services: PipelineServices, lock: JobLock, settings: WebSettings) -> APIRouter:
    """
    Build the compare endpoints.

    Args:
        services: Gives access to both pipelines.
        lock: Shared by every long job.
        settings: Upload limits.

    Returns:
        Router with the compare endpoints.
    """
    router = APIRouter(prefix="/api/compare")

    @router.post("")
    async def compare(body: CompareRequest, x_collection: Annotated[str | None, Header()] = None) -> Response:
        """
        Answer one question with one setup, as a stream of events like the chat.
        """

        def prepare() -> AnswerStream | Response:
            services.check_collection(x_collection)
            # Also for basic, so both answers come from the same documents
            if not services.is_compare_ready:
                message = "This collection has no matching copy for the full setup. Start the app with ./run.sh --demo."
                return JSONResponse(error_body("compare_unavailable", message), status_code=409)
            pipeline = services.get_full_pipeline() if body.setup == "full" else services.get_pipeline()
            # The chunks were cut by this rule when the documents were stored
            switches = {key: value for key, value in CONFIGURATIONS[body.setup].items() if key != "chunk_strategy"}
            return pipeline.query_stream(
                body.question, system_prompt=body.domain, refuse_injection=body.refuse_injection, **switches
            )

        return await start_answer(lock, prepare)

    @router.post("/documents")
    async def add_to_copy(request: Request, x_collection: Annotated[str | None, Header()] = None) -> Response:
        """
        Ingest one file into the copy for ``full``. The open collection does not change.
        """

        def open_pipeline() -> RAGPipeline:
            services.check_collection(x_collection)
            return services.get_full_pipeline()

        return await store_upload(request, lock, settings, open_pipeline)

    return router
