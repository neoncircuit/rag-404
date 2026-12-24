"""
Endpoints for summaries, collections and models.
"""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Header, Response
from fastapi.responses import JSONResponse

from api.answers import start_answer
from api.errors import error_body, error_response
from api.jobs import JobLock, run_job
from api.schemas import NameRequest, NewCollection
from api.services import PipelineServices
from src.rag.answer_stream import AnswerStream
from src.rag.vectorstore import ChromaVectorStore


def _not_found(what: str) -> JSONResponse:
    """
    Build the reply for a name that does not exist.
    """
    return JSONResponse(error_body("not_found", f"{what} not found."), status_code=404)


def _describe_collections(store: ChromaVectorStore, status: int = 200) -> JSONResponse:
    """
    Build the reply with all collections and the current one.
    """
    body = {"current": store.collection_name, "collections": sorted(store.list_collections())}
    return JSONResponse(body, status_code=status)


def create_library_router(services: PipelineServices, lock: JobLock) -> APIRouter:
    """
    Build the endpoints. Everything that changes something takes the job lock.

    Args:
        services: Gives access to the store, the pipeline and the models.
        lock: Shared by every long job.

    Returns:
        Router with the endpoints.
    """
    router = APIRouter(prefix="/api")

    @router.post("/documents/{document_id}/summary")
    async def summarize(document_id: str, x_collection: Annotated[str | None, Header()] = None) -> Response:
        """
        Summarize one document as a stream of events.
        """

        def prepare() -> AnswerStream | Response:
            services.check_collection(x_collection)
            if all(item["document_id"] != document_id for item in services.get_store().list_documents()):
                return _not_found("Document")
            return services.get_pipeline().summarize_document(document_id=document_id)

        return await start_answer(lock, prepare)

    @router.get("/collections")
    async def list_collections() -> Response:
        """
        List the collections. Works without a model.
        """
        try:
            return await asyncio.to_thread(lambda: _describe_collections(services.get_store()))
        except Exception as err:
            return error_response(err)

    @router.post("/collections")
    async def create_collection(body: NewCollection) -> Response:
        """
        Create an empty collection, without switching to it.
        """

        def work() -> Response:
            store = services.get_store()
            if body.name in store.list_collections():
                message = "A collection with this name exists already."
                return JSONResponse(error_body("exists", message), status_code=409)
            store.create_collection(body.name)
            return _describe_collections(store, status=201)

        return await run_job(lock, work)

    @router.put("/collections/current")
    async def switch_collection(body: NameRequest) -> Response:
        """
        Switch to an existing collection.
        """

        def work() -> Response:
            store = services.get_store()
            # The store would create a missing one
            if body.name not in store.list_collections():
                return _not_found("Collection")
            store.switch_collection(body.name)
            return _describe_collections(store)

        return await run_job(lock, work)

    @router.delete("/collections/{name}")
    async def delete_collection(name: str) -> Response:
        """
        Delete a collection with its documents, unless it is the current one.
        """

        def work() -> Response:
            store = services.get_store()
            if name == store.collection_name:
                message = "Switch to another collection before deleting this one."
                return JSONResponse(error_body("in_use", message), status_code=409)
            if name not in store.list_collections():
                return _not_found("Collection")
            store.delete_collection(name)
            return Response(status_code=204)

        return await run_job(lock, work)

    @router.get("/models")
    async def list_models() -> Response:
        """
        List the installed models that can answer.
        """
        try:
            return JSONResponse(await asyncio.to_thread(services.list_models))
        except Exception as err:
            return error_response(err)

    @router.put("/models/current")
    async def switch_model(body: NameRequest) -> Response:
        """
        Load another installed model.
        """
        return await run_job(
            lock,
            lambda: JSONResponse({"current": body.name}) if services.switch_model(body.name) else _not_found("Model"),
        )

    return router
