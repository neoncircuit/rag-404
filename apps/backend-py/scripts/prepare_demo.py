#!/usr/bin/env python3
"""
Gets a running app ready for a demo, through its local API.

The models live in the app's process, so they are loaded there by asking a real question.
"""

import argparse
import json
import signal
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api.settings import load_web_settings
from config import PROJECT_ROOT, get_model_config, resolve_path
from scripts.local_app import LocalApp
from src.handlers.error_handler import DemoError
from src.llm.utils import create_client

COLLECTION = "demo"
SAMPLE = resolve_path("data/samples/1487-1994-sjls-jul-171.pdf")
QUESTION = "Who was the plaintiff in Pang Koi Fa v Lim Djoe Phing and what was her relationship to the deceased?"
WAIT_SECONDS = 180
POLL_SECONDS = 1
KEEP_MINUTES = 180  # By itself, Ollama unloads a model after a few minutes without a question


@dataclass(frozen=True)
class DemoReport:
    """
    What is ready.

    Args:
        model: Model that answered.
        chunks: Number of stored pieces of the article.
        seconds: Time the test question took, including loading the model.
        warnings: Things to know that do not stop the demo.
    """

    model: str
    chunks: int
    seconds: float
    warnings: tuple[str, ...]


def wait_until_ready(app: LocalApp, wait_seconds: float, is_starting: bool) -> dict:
    """
    Wait until the app has loaded its models.

    Args:
        app: The app.
        wait_seconds: Longest time to wait.
        is_starting: Also wait for an app that does not answer yet.

    Returns:
        Reply of ``GET /api/status``.

    Raises:
        DemoError: If it takes too long.
    """
    deadline = time.monotonic() + wait_seconds
    while True:
        try:
            status = app.json("GET", "/api/status")
        except OSError as err:
            problem = f"The app does not answer on {app.url}. Start it with ./run.sh --demo"
            if not is_starting:
                raise DemoError(problem) from err
        else:
            if status["ready"]:
                return status
            is_reachable = status["llm_reachable"]
            problem = (
                f"The models did not load in {wait_seconds:.0f} s, see the app's log"
                if is_reachable
                else "Ollama does not answer"
            )
        if time.monotonic() >= deadline:
            raise DemoError(problem)
        time.sleep(POLL_SECONDS)


def open_collection(app: LocalApp, sample_name: str) -> None:
    """
    Open the demo collection, unless it holds documents of someone else.

    Args:
        app: The app.
        sample_name: The only file name that may be in there.
    """
    collections = app.json("GET", "/api/collections")
    if COLLECTION not in collections["collections"]:
        app.json("POST", "/api/collections", {"name": COLLECTION})
    app.json("PUT", "/api/collections/current", {"name": COLLECTION})
    others = [item["filename"] for item in app.json("GET", "/api/documents") if item["filename"] != sample_name]
    if others:
        app.json("PUT", "/api/collections/current", {"name": collections["current"]})
        names = ", ".join(others)
        raise DemoError(f"The collection '{COLLECTION}' has other documents, so nothing was changed: {names}")


def ask(app: LocalApp) -> list[str]:
    """
    Ask one question, which loads every model an answer needs.

    Args:
        app: The app, with the demo collection open.

    Returns:
        Warnings of the safety check.

    Raises:
        DemoError: If there is no answer with sources.
    """
    body = json.dumps({"question": QUESTION, "settings": {"domain": "legal"}}).encode()
    reply = app.call("POST", "/api/chat", body, {"Content-Type": "application/json", "X-Collection": COLLECTION})
    events = [block.split("\ndata: ", 1) for block in reply.strip().split("\n\n")]
    parsed = [(name.removeprefix("event: "), json.loads(data)) for name, data in events]
    last_name, last = parsed[-1]
    if last_name != "done":
        raise DemoError(f"The test question failed: {last.get('message', 'the answer stopped early')}")
    if last["refusal"]:
        raise DemoError(f"The test question was refused ({last['refusal']})")
    if not any(data["sources"] for name, data in parsed if name == "sources"):
        raise DemoError("The answer to the test question has no sources")
    if not "".join(data["text"] for name, data in parsed if name == "token").strip():
        raise DemoError("The answer to the test question is empty")
    return last["validation"]["warnings"]


def keep_model_loaded(model: str) -> None:
    """
    Stop Ollama from unloading the model during a break.

    Args:
        model: Model the app uses.
    """
    client = create_client("ollama", host=get_model_config()["ollama"]["host"])
    client.load_model(model)
    client.keep_loaded(KEEP_MINUTES)


def prepare(
    app: LocalApp,
    sample: Path,
    wait_seconds: float,
    keep_loaded: Callable[[str], None],
    is_starting: bool = False,
) -> DemoReport:
    """
    Get the app ready.

    Args:
        app: The app.
        sample: Document to show.
        wait_seconds: Longest time to wait for the models.
        keep_loaded: Keeps an Ollama model in memory.
        is_starting: Also wait for an app that does not answer yet.

    Returns:
        What is ready.

    Raises:
        DemoError: If the demo would not work.
    """
    if not sample.is_file():
        raise DemoError(f"The sample document is missing: {sample}")
    status = wait_until_ready(app, wait_seconds, is_starting)
    try:
        open_collection(app, sample.name)
        headers = {"X-Filename": quote(sample.name), "X-Collection": COLLECTION}
        added = json.loads(app.call("POST", "/api/documents", sample.read_bytes(), headers))
        started = time.monotonic()
        warnings = [f"Safety check of the test answer: {text}" for text in ask(app)]
        seconds = time.monotonic() - started
    except OSError as err:
        raise DemoError(f"The app stopped answering: {err}") from err
    if status["backend"] == "ollama":
        try:
            keep_loaded(status["model"])
        except Exception as err:  # The demo works without it
            warnings.append(f"Ollama may unload the model after a few minutes without a question: {err}")
    return DemoReport(status["model"], added["chunks_created"], seconds, tuple(warnings))


def main(argv: list[str] | None = None) -> int:
    """
    Prepare the app on the configured port.

    Args:
        argv: Arguments to parse. Defaults to ``sys.argv[1:]``.

    Returns:
        Exit code.
    """
    parser = argparse.ArgumentParser(description="Get the running app ready for a demo.")
    parser.add_argument("--starting", action="store_true", help="wait for an app that was started just now")
    args = parser.parse_args(argv)
    # A background job of run.sh starts with Ctrl+C ignored
    signal.signal(signal.SIGINT, signal.default_int_handler)
    load_dotenv(PROJECT_ROOT / ".env")
    settings = load_web_settings()
    app = LocalApp(settings.host, settings.port)
    print(f"Preparing the demo on {app.url} ...", flush=True)
    try:
        report = prepare(app, SAMPLE, WAIT_SECONDS, keep_model_loaded, args.starting)
    except KeyboardInterrupt:
        return 130
    except DemoError as err:
        print(f"\nDemo NOT ready. {err}\n", file=sys.stderr, flush=True)
        return 1
    for warning in report.warnings:
        print(f"Warning: {warning}")
    print(
        f"\nDemo ready: {app.url} (reload the page if it is open)\n"
        f"Collection '{COLLECTION}', {report.chunks} chunks, {report.model}, "
        f"test question answered in {report.seconds:.0f} s\n",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
