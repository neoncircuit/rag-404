"""
Steps of the demo preparation that talk to the app.
"""

import json
from pathlib import Path
from urllib.parse import quote

from api.pipelines import COPY_SUFFIX
from scripts.local_app import LocalApp
from src.handlers.error_handler import DemoError

COLLECTION = "demo"
QUESTION = "Who was the plaintiff in Pang Koi Fa v Lim Djoe Phing and what was her relationship to the deceased?"


def open_collection(app: LocalApp, name: str, sample_name: str) -> None:
    """
    Open a collection of the demo, unless it holds documents of someone else.

    Args:
        app: The app.
        name: Collection to open. Created if missing.
        sample_name: The only file name that may be in there.
    """
    collections = app.json("GET", "/api/collections")
    if name not in collections["collections"]:
        app.json("POST", "/api/collections", {"name": name})
    app.json("PUT", "/api/collections/current", {"name": name})
    others = [item["filename"] for item in app.json("GET", "/api/documents") if item["filename"] != sample_name]
    if others:
        app.json("PUT", "/api/collections/current", {"name": collections["current"]})
        names = ", ".join(others)
        raise DemoError(f"The collection '{name}' has other documents, so nothing was changed: {names}")


def add_sample(app: LocalApp, path: str, sample: Path) -> int:
    """
    Upload the article. The same content again replaces the earlier copy.

    Args:
        app: The app, with the demo collection open.
        path: Upload endpoint.
        sample: Document to upload.

    Returns:
        Number of stored chunks.
    """
    headers = {"X-Filename": quote(sample.name), "X-Collection": COLLECTION}
    return json.loads(app.call("POST", path, sample.read_bytes(), headers))["chunks_created"]


def ask(app: LocalApp, path: str = "/api/chat", options: dict | None = None) -> list[str]:
    """
    Ask one question, which loads every model an answer needs.

    Args:
        app: The app, with the demo collection open.
        path: Endpoint that answers.
        options: Fields next to the question. Defaults to the legal domain of the chat.

    Returns:
        Warnings of the safety check.

    Raises:
        DemoError: If there is no answer with sources.
    """
    body = json.dumps({"question": QUESTION, **(options or {"settings": {"domain": "legal"}})}).encode()
    reply = app.call("POST", path, body, {"Content-Type": "application/json", "X-Collection": COLLECTION})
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


def prepare_compare(app: LocalApp, sample: Path) -> list[str]:
    """
    Store the article a second time for the ``full`` setup and answer once with it, which loads the re-ranker.

    Args:
        app: The app, with the demo collection open. It is open again at the end.
        sample: The article.

    Returns:
        Warnings of the safety check.

    Raises:
        DemoError: If the Compare view would not work.
    """
    # Opened only to look: someone may use the name for their own documents
    try:
        open_collection(app, COLLECTION + COPY_SUFFIX, sample.name)
    finally:
        app.json("PUT", "/api/collections/current", {"name": COLLECTION})
    add_sample(app, "/api/compare/documents", sample)
    return ask(app, "/api/compare", {"setup": "full", "domain": "legal"})
