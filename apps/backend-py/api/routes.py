"""
Endpoints for health, status, settings and chat.
"""

import asyncio

from fastapi import APIRouter
from fastapi.responses import JSONResponse, Response

from api.errors import error_body, error_response
from api.jobs import AnswerResponse, JobLock
from api.schemas import ChatRequest, describe_settings
from api.services import PipelineServices
from api.settings import WebSettings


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
        return describe_settings(web.max_upload_mb)

    @router.post("/chat")
    async def chat(body: ChatRequest) -> Response:
        """
        Answer one question as a stream of events.
        """
        if not lock.try_acquire():
            return JSONResponse(error_body("busy", "Another answer is being generated."), status_code=409)
        try:
            pipeline = await asyncio.to_thread(services.get_pipeline)
            stream = pipeline.query_stream(
                body.question,
                n_results=body.settings.n_results,
                max_tokens=body.settings.max_tokens,
                temperature=body.settings.temperature,
                system_prompt=body.settings.domain,
                min_confidence=body.settings.min_confidence,
                history=[item.model_dump() for item in body.history],
            )
        except Exception as err:
            lock.release()
            return error_response(err)
        except BaseException:
            # The request was cancelled, for example by a server shutdown
            lock.release()
            raise
        return AnswerResponse(stream, lock)

    return router
