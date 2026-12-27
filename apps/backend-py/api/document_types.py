"""
Endpoint for correcting the type of a stored document.
"""

from typing import Annotated

from fastapi import APIRouter, Header, Response
from fastapi.responses import JSONResponse

from api.errors import error_body
from api.jobs import JobLock, run_job
from api.schemas import TypeRequest
from api.services import PipelineServices
from src.rag.document_types import correct_type, type_names


def create_document_types_router(services: PipelineServices, lock: JobLock) -> APIRouter:
    """
    Build the endpoint.

    Args:
        services: Gives access to the store.
        lock: Shared by every long job.

    Returns:
        Router with the endpoint.
    """
    router = APIRouter(prefix="/api")

    @router.put("/documents/{document_id}/type")
    async def set_type(
        document_id: str, body: TypeRequest, x_collection: Annotated[str | None, Header()] = None
    ) -> Response:
        """
        Store the type the user chose. Works without a model.
        """
        if body.type not in type_names():
            return JSONResponse(error_body("invalid_request", "There is no such document type."), status_code=422)

        def work() -> Response:
            services.check_collection(x_collection)
            if not correct_type(services.get_store(), document_id, body.type):
                return JSONResponse(error_body("not_found", "Document not found."), status_code=404)
            return JSONResponse({"document_type": body.type, "document_type_by": "user"})

        return await run_job(lock, work)

    return router
