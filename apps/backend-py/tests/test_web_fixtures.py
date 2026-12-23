"""Verify frontend stream fixtures against the real API formatter."""

from __future__ import annotations

import json
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import create_app
from api.settings import WebSettings
from src.rag.answer_stream import AnswerStream
from tests.api_fakes import BASE_URL, FakeServices, Script, good_answer, make_client
from tests.eval_fakes import write_results

FIXTURES = Path(__file__).resolve().parents[3] / "apps" / "frontend-ts" / "tests" / "fixtures"


def refusal(stream: AnswerStream) -> Generator[str, None, None]:
    """Script for the low-confidence refusal fixture."""
    stream.set_refusal("low_confidence")
    stream.set_validation(True, [])
    yield "I don't have enough confidence."


@pytest.mark.parametrize(
    ("name", "script", "question"),
    [
        ("answer.txt", good_answer, "What did the court decide?"),
        ("refusal.txt", refusal, "What did the court decide?"),
    ],
)
def test_fixture_matches_real_api(name: str, script: Script, question: str) -> None:
    """A fixture is exactly the reply produced by the API."""
    reply = make_client(FakeServices(script)).post("/api/chat", json={"question": question})
    assert reply.status_code == 200
    assert reply.text == (FIXTURES / name).read_text(encoding="utf-8")


def test_results_fixture_matches_real_api(tmp_path: Path) -> None:
    """The page tests use what the API sends for files with the project's own aggregates."""
    write_results(tmp_path)
    client = TestClient(create_app(WebSettings(), FakeServices(), evals_folder=tmp_path), base_url=BASE_URL)
    names = [run["name"] for run in client.get("/api/evals").json()["runs"]]
    replies = {
        "list": client.get("/api/evals").json(),
        **{name: client.get(f"/api/evals/{name}").json() for name in names},
    }
    assert replies == json.loads((FIXTURES / "evals.json").read_text(encoding="utf-8"))
