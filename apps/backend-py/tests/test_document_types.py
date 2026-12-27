"""Tests for suggesting the type of a document. The model is a fake."""

from __future__ import annotations

import pytest

from config import get_model_config, get_prompt_config
from src.rag.document_types import UNKNOWN, DocumentTyper, opening_text, type_names

CONFIG = {"suggest": True, "characters": 50, "types": {"judgment": "a decision", "patient_record": "notes"}}


class FakeModel:
    """Gives a fixed reply and keeps the prompts."""

    def __init__(self, reply: str = "judgment", error: Exception | None = None) -> None:
        self.reply = reply
        self.error = error
        self.calls: list[tuple[str, dict]] = []

    def generate(self, prompt: str, **options: object) -> str:
        self.calls.append((prompt, options))
        if self.error:
            raise self.error
        return self.reply


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ("judgment", "judgment"),
        (" Judgment.\n", "judgment"),
        ("**patient record**", "patient_record"),
        ("patient_record\nIt lists a diagnosis.", "patient_record"),
        ("unknown", UNKNOWN),
        ("recipe", UNKNOWN),
        ("It is a judgment", UNKNOWN),
        ("judgment or patient_record", UNKNOWN),
        ("", UNKNOWN),
    ],
)
def test_only_a_word_from_the_list_is_accepted(reply: str, expected: str) -> None:
    """An order hidden in the document can at worst cause a wrong label."""
    assert DocumentTyper(FakeModel(reply), CONFIG).suggest("Text") == expected


def test_a_failing_model_gives_unknown() -> None:
    """A suggestion is never worth losing an upload."""
    assert DocumentTyper(FakeModel(error=RuntimeError("down")), CONFIG).suggest("Text") == UNKNOWN


def test_no_text_gives_unknown_without_asking() -> None:
    """The model would guess."""
    model = FakeModel()
    assert DocumentTyper(model, CONFIG).suggest(" \n ") == UNKNOWN
    assert model.calls == []


def test_the_model_sees_the_list_and_only_the_start() -> None:
    """Braces in the document are kept, and the answer is the same every time."""
    model = FakeModel()
    DocumentTyper(model, CONFIG).suggest("{start}" + "x" * 100 + "END")
    prompt, options = model.calls[0]
    assert "- judgment: a decision" in prompt and "- patient_record: notes" in prompt
    assert "{start}" in prompt and "END" not in prompt
    assert options["temperature"] == 0


def test_opening_text_joins_pages_until_the_limit() -> None:
    """The first page of a PDF may hold only a title."""
    assert opening_text(["Title", " ", "Body text"], 10) == "Title\n\nBod"


def test_it_is_off_by_default_and_the_list_is_complete() -> None:
    """The list agreed by James; unknown is always last."""
    config = get_model_config()["document_types"]
    assert config["suggest"] is False
    assert config["characters"] == 2000
    assert type_names() == [
        "study", "guideline", "patient_record", "operation_report", "drug_information", "staff_record",
        "judgment", "article", "contract", "legislation", UNKNOWN,
    ]  # fmt: skip
    template = get_prompt_config()["document_type"]
    assert "{types}" in template and "{text}" in template
