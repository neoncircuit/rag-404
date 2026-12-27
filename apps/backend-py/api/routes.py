"""
Endpoints for health, status, settings and chat.
"""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Header
from fastapi.responses import Response

from api.answers import start_answer
from api.jobs import JobLock
from api.schemas import ChatRequest, describe_settings
from api.services import PipelineServices
from api.settings import WebSettings, document_type_choices, max_context_chunks, question_guard_default
from src.rag.answer_stream import AnswerStream


def create_router(services: PipelineServices, lock: JobLock, web: WebSettings) -> APIRouter:
    """
    Build the endpoints.

    Args:
        services: Gives access to the pipeline.
        lock: Shared by every long job.
        web: Web settings with the upload size limit.

    Returns:
        Router with all endpoints.
    """
    router = APIRouter(prefix="/api")

    @router.get("/health")
    async def health() -> dict:
        """
        Confirm that the server is up, without touching a model.
        """
        return {"status": "ok"}

    @router.get("/status")
    async def status() -> dict:
        """
        Describe the server. Runs in a thread because it asks Ollama and the GPU driver.
        """
        return {**await asyncio.to_thread(services.status), "busy": lock.busy}

    @router.get("/settings")
    async def settings() -> dict:
        """
        List defaults and limits.
        """
        offered = describe_settings(web.max_upload_mb, max_context_chunks(), question_guard_default())
        return {**offered, "document_types": document_type_choices()}

    @router.post("/chat")
    async def chat(body: ChatRequest, x_collection: Annotated[str | None, Header()] = None) -> Response:
        """
        Answer one question as a stream of events.
        """

        def prepare() -> AnswerStream:
            services.check_collection(x_collection)
            return services.get_pipeline().query_stream(
                body.question,
                n_results=body.settings.n_results,
                max_tokens=body.settings.max_tokens,
                temperature=body.settings.temperature,
                system_prompt=body.settings.domain,
                min_confidence=body.settings.min_confidence,
                history=[item.model_dump() for item in body.history],
                refuse_injection=body.settings.refuse_injection,
                document_types=body.settings.document_types,
            )

        return await start_answer(lock, prepare)

    return router
