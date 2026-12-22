"""Verify frontend stream fixtures against the real API formatter."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest

from src.rag.answer_stream import AnswerStream
from tests.api_fakes import FakeServices, Script, good_answer, make_client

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
