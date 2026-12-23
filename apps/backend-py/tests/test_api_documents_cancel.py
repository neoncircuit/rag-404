"""Tests for a cancelled upload job."""

from __future__ import annotations

import asyncio
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from pathlib import Path

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.main import create_app
from api.settings import WebSettings
from tests.api_fakes import BASE_URL, FakeServices


def test_cancelled_upload_keeps_the_lock_until_its_work_ends(temp_paths: list[str]) -> None:
    """Cancelling the request leaves the worker thread in charge of the lock and temp file."""
    services = FakeServices()
    started, finish = threading.Event(), threading.Event()
    seen: dict[str, str] = {}

    def hook(file_path: str, _name: str | None) -> None:
        seen["path"] = file_path
        started.set()
        assert finish.wait(5)

    services.pipeline.ingest_hook = hook
    app = create_app(WebSettings(), services)

    async def scenario() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url=BASE_URL) as client:
            task = asyncio.create_task(
                client.post(
                    "/api/documents",
                    content=b"hello",
                    headers={"X-Filename": "cancelled.txt"},
                )
            )
            deadline = time.monotonic() + 5
            while not started.is_set():
                assert time.monotonic() < deadline, "ingest did not start"
                await asyncio.sleep(0.01)

            assert (await client.get("/api/status")).json()["busy"] is True
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

            assert (await client.get("/api/status")).json()["busy"] is True
            assert Path(seen["path"]).exists()
            busy = await client.post(
                "/api/documents/preview",
                content=b"x",
                headers={"X-Filename": "second.txt"},
            )
            assert busy.status_code == 409

            finish.set()
            deadline = time.monotonic() + 5
            while (await client.get("/api/status")).json()["busy"]:
                assert time.monotonic() < deadline, "lock was not released"
                await asyncio.sleep(0.01)
            assert (await client.get("/api/status")).json()["busy"] is False

    asyncio.run(scenario())
    assert temp_paths and not Path(temp_paths[0]).exists()
    assert services.pipeline.ingest_calls == [(seen["path"], "cancelled.txt")]


def test_upload_cancelled_before_a_thread_is_free_still_releases_the_lock(temp_paths: list[str]) -> None:
    """The work waits for a thread. Dropping it would block the app until a restart."""
    app = create_app(WebSettings(), FakeServices())
    free = threading.Event()

    async def scenario() -> None:
        executor = ThreadPoolExecutor(1)
        asyncio.get_running_loop().set_default_executor(executor)
        executor.submit(free.wait, 5)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=BASE_URL) as client:
            upload = client.post("/api/documents", content=b"hello", headers={"X-Filename": "a.txt"})
            task = asyncio.create_task(upload)
            while not temp_paths:
                await asyncio.sleep(0.01)
            await asyncio.sleep(0.05)
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
            free.set()
            deadline = time.monotonic() + 5
            while (await client.get("/api/status")).json()["busy"]:
                assert time.monotonic() < deadline, "lock was not released"
                await asyncio.sleep(0.01)

    asyncio.run(scenario())
    assert not Path(temp_paths[0]).exists()


def test_disconnect_while_sending_removes_the_file_and_frees_the_lock(temp_paths: list[str]) -> None:
    """The browser is closed halfway through the file."""
    services = FakeServices()
    app = create_app(WebSettings(), services)
    messages = [{"type": "http.request", "body": b"half", "more_body": True}, {"type": "http.disconnect"}]

    async def receive() -> dict:
        return messages.pop(0) if messages else {"type": "http.disconnect"}

    async def send(_message: dict) -> None:
        return None

    scope = {
        "type": "http",
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/api/documents",
        "raw_path": b"/api/documents",
        "query_string": b"",
        "headers": [(b"host", b"127.0.0.1:8404"), (b"x-filename", b"a.txt")],
    }
    asyncio.run(app(scope, receive, send))
    assert len(temp_paths) == 1 and not Path(temp_paths[0]).exists()
    assert services.pipeline.ingest_calls == []
    assert is_busy(app) is False


def is_busy(app: FastAPI) -> bool:
    """Read the busy state of an app."""
    return TestClient(app, base_url=BASE_URL).get("/api/status").json()["busy"]
