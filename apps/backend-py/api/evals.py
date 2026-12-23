"""
Endpoints for the results of evaluation runs.
"""

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from api.errors import error_body
from api.eval_files import list_runs


def create_evals_router(folder: Path) -> APIRouter:
    """
    Build the results endpoints. They only read, so they need no job lock.

    Args:
        folder: Folder of the results files.

    Returns:
        Router with the results endpoints.
    """
    router = APIRouter(prefix="/api")

    @router.get("/evals")
    def list_evals() -> dict:
        """
        List the runs without their measures, newest first.
        """
        runs, unreadable = list_runs(folder)
        short = [{**run, "configs": [config["name"] for config in run["configs"]]} for run in runs]
        return {"runs": short, "unreadable": unreadable}

    @router.get("/evals/{name}")
    def read_eval(name: str) -> JSONResponse:
        """
        Send one listed run. The name is compared, never used as a path.
        """
        for run in list_runs(folder)[0]:
            if run["name"] == name:
                return JSONResponse(run)
        return JSONResponse(error_body("not_found", "Results not found."), status_code=404)

    return router
