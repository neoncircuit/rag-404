"""
Endpoints for listing, previewing, adding and deleting documents.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Header, Request, Response
from fastapi.responses import JSONResponse

from api.errors import error_body, error_response
from api.events import base_name
from api.jobs import JobLock, busy_reply, in_thread
from api.services import PipelineServices
from api.settings import WebSettings
from api.uploads import build_preview, clean_filename, remove_temp, save_upload, upload_suffix
from src.handlers.error_handler import DocumentIngestionError
from src.rag.pipeline import RAGPipeline


async def _accept_upload(
    request: Request,
    lock: JobLock,
    settings: WebSettings,
) -> tuple[str, str] | JSONResponse:
    """
    Check a name and type, then read the body into a temporary file.

    Args:
        request: Upload request.
        lock: Job lock, claimed before reading the file.
        settings: Upload size limit.

    Returns:
        Temporary path and clean name, or an error reply. On success the caller owns both.
    """
    if not lock.try_acquire():
        return busy_reply()
    tmp_path: str | None = None
    handed_off = False
    try:
        filename = clean_filename(request.headers.get("x-filename"))
        if filename is None:
            message = "The file name is missing or not usable."
            return JSONResponse(error_body("invalid_request", message), status_code=422)
        suffix = upload_suffix(filename)
        if suffix is None:
            message = "Only .pdf, .txt, .md and .docx files are accepted."
            return JSONResponse(error_body("unsupported_file", message), status_code=415)
        max_bytes = settings.max_upload_mb * 1024 * 1024
        tmp_path, too_large = await save_upload(request, suffix, max_bytes)
        if too_large:
            message = f"The file is larger than {settings.max_upload_mb} MB."
            return JSONResponse(error_body("file_too_large", message), status_code=413)
        handed_off = True
        return tmp_path, filename
    finally:
        if not handed_off:
            remove_temp(tmp_path)
            lock.release()


def _run_upload_job(lock: JobLock, tmp_path: str, work: Callable[[], dict]) -> dict:
    """
    Run one upload job in its worker thread, then clean up and release the lock.

    Args:
        lock: Lock held for this job.
        tmp_path: Temporary upload path.
        work: Extract preview or ingest the file.

    Returns:
        Payload to send back to the browser.
    """
    try:
        return work()
    finally:
        remove_temp(tmp_path)
        lock.release()


async def store_upload(
    request: Request, lock: JobLock, settings: WebSettings, open_pipeline: Callable[[], RAGPipeline]
) -> Response:
    """
    Ingest one uploaded file.

    Args:
        request: Upload request.
        lock: Shared job lock.
        settings: Upload size limit.
        open_pipeline: Checks the request and returns the pipeline that stores the file. Runs in a worker thread.

    Returns:
        Name, number of chunks and time, or an error reply.
    """
    try:
        received = await _accept_upload(request, lock, settings)
    except Exception as err:
        return error_response(err, upload=True)
    if isinstance(received, JSONResponse):
        return received
    tmp_path, filename = received

    def work() -> dict:
        result = open_pipeline().ingest(tmp_path, original_name=filename)
        if result.chunks_created <= 0:
            raise DocumentIngestionError("upload", "No text was found")
        return {"chunks_created": result.chunks_created, "seconds": round(result.time_elapsed, 2)}

    try:
        payload = await in_thread(lambda: _run_upload_job(lock, tmp_path, work))
    except Exception as err:
        return error_response(err, upload=True)
    return JSONResponse({"filename": filename, **payload})


def create_documents_router(services: PipelineServices, lock: JobLock, settings: WebSettings) -> APIRouter:
    """
    Build the document endpoints.

    Args:
        services: Gives access to the shared store and pipeline.
        lock: Shared by every long job.
        settings: Upload limits.

    Returns:
        Router with the document endpoints.
    """
    router = APIRouter(prefix="/api")

    @router.get("/documents")
    async def list_documents() -> Response:
        """
        List the documents in the current collection. Works without a model.
        """
        try:
            documents = await asyncio.to_thread(lambda: services.get_store().list_documents())
        except Exception as err:
            return error_response(err, upload=True)
        # Documents added by a script may have their path as name
        return JSONResponse([{**item, "filename": base_name(item["filename"])} for item in documents])

    @router.post("/documents/preview")
    async def preview_document(request: Request) -> Response:
        """
        Extract text for a preview from a temporary copy, storing nothing.
        """
        try:
            received = await _accept_upload(request, lock, settings)
        except Exception as err:
            return error_response(err, upload=True)
        if isinstance(received, JSONResponse):
            return received
        tmp_path, filename = received
        try:
            preview = await in_thread(lambda: _run_upload_job(lock, tmp_path, lambda: build_preview(tmp_path)))
        except Exception as err:
            return error_response(err, upload=True)
        return JSONResponse({"filename": filename, **preview})

    @router.post("/documents")
    async def add_document(request: Request, x_collection: Annotated[str | None, Header()] = None) -> Response:
        """
        Ingest one uploaded file. The same content again replaces the earlier copy.
        """

        def open_pipeline() -> RAGPipeline:
            services.check_collection(x_collection)
            return services.get_pipeline()

        return await store_upload(request, lock, settings, open_pipeline)

    @router.delete("/documents/{document_id}")
    async def delete_document(document_id: str, x_collection: Annotated[str | None, Header()] = None) -> Response:
        """
        Delete a document from the vector store; the keyword index follows the store.
        """
        if not lock.try_acquire():
            return busy_reply()

        def work() -> int:
            try:
                services.check_collection(x_collection)
                return services.get_store().delete_by_document_id(document_id)
            finally:
                lock.release()

        try:
            deleted = await in_thread(work)
        except Exception as err:
            return error_response(err, upload=True)
        if deleted == 0:
            return JSONResponse(error_body("not_found", "Document not found."), status_code=404)
        return Response(status_code=204)

    return router
