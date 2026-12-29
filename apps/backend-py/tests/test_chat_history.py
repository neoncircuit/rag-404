"""Tests that a long chat never pushes rules and sources out of the prompt."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.rag.chat_history import dropped_note, fit_history, format_history
from src.rag.pipeline import RAGPipeline
from src.rag.query_rewriter import QueryRewriter
from src.rag.vectorstore import ChromaVectorStore

CONTEXT_SIZE = 4096
FACT = "The court dismissed the claim of the plaintiff."


def chat(pairs: int, words: int = 1) -> list[dict]:
    """Conversation with numbered questions and answers of a given length."""
    return [
        message
        for number in range(1, pairs + 1)
        for message in (
            {"role": "user", "content": f"question-{number}"},
            {"role": "assistant", "content": f"answer-{number} " + "word " * words},
        )
    ]


def count(text: str) -> int:
    """Estimate like the one for Ollama."""
    return len(text) // 4


def fits(prompt: str, reply_tokens: int) -> bool:
    """Also if the text has 20% more tokens than estimated."""
    return count(prompt) * 1.2 + reply_tokens <= CONTEXT_SIZE


class TestFitHistory:
    def test_short_chat_is_unchanged(self, llm: MagicMock) -> None:
        assert fit_history(chat(3), "rules", 512, llm) == chat(3)

    def test_keeps_the_newest_whole_pairs_in_order(self, llm: MagicMock) -> None:
        history = chat(10, words=400)
        kept = fit_history(history, "rules", 512, llm)
        assert 0 < len(kept) < len(history)
        assert kept == history[-len(kept) :]
        assert kept[0]["role"] == "user"
        assert fits("rules" + format_history(kept), 512)

    def test_no_room_keeps_nothing(self, llm: MagicMock) -> None:
        assert fit_history(chat(2), "x" * 50_000, 512, llm) == []

    def test_note_only_if_something_was_left_out(self) -> None:
        assert dropped_note(chat(2), chat(2)) == []
        assert "last 2 questions" in dropped_note(chat(5), chat(5)[-4:])[0]
        assert "last question and its answer" in dropped_note(chat(5), chat(5)[-2:])[0]
        assert "were not used" in dropped_note(chat(5), [])[0]


@pytest.fixture
def llm() -> MagicMock:
    """Model that remembers its prompts."""
    model = MagicMock(model_name="fake", context_size=CONTEXT_SIZE)
    model.count_tokens.side_effect = count
    model.generate.return_value = "What did the court decide about the claim?"
    model.generate_stream.side_effect = lambda *_, **__: iter(["Dismissed. [1]"])
    return model


@pytest.fixture
def pipeline(llm: MagicMock, tmp_path: Path) -> Generator[RAGPipeline, None, None]:
    """Pipeline with one stored document."""
    embedding = MagicMock(model_name="fake")
    embedding.embed_query.side_effect = lambda text: [1.0, 0.0]
    embedding.embed_documents.side_effect = lambda texts, **_: [[1.0, 0.0] for _ in texts]
    store = ChromaVectorStore(persist_directory=str(tmp_path / "chroma"), collection_name="test")
    rag = RAGPipeline(llm_client=llm, embedding_client=embedding, vectorstore=store)
    file = tmp_path / "case.txt"
    file.write_text(FACT)
    rag.ingest(str(file))
    yield rag


def test_long_chat_fits_in_both_answer_paths(pipeline: RAGPipeline, llm: MagicMock) -> None:
    history = chat(10, words=400)
    answer = pipeline.query("And then?", history=history)
    whole_prompt = llm.generate.call_args.args[0]
    stream = pipeline.query_stream("And then?", history=history)
    list(stream)
    prompt = llm.generate_stream.call_args.args[0]

    assert prompt == whole_prompt
    assert fits(prompt, 512)
    assert FACT in prompt and "And then?" in prompt
    assert prompt.startswith(whole_prompt[:200])
    assert "question-10" in prompt and "question-1\n" not in prompt
    assert stream.validation_passed and answer.validation_passed
    assert "were used from this chat" in " ".join(stream.validation_warnings)
    assert stream.validation_warnings == answer.validation_warnings


def test_short_chat_has_all_messages_and_no_note(pipeline: RAGPipeline, llm: MagicMock) -> None:
    stream = pipeline.query_stream("And then?", history=chat(3))
    list(stream)
    assert format_history(chat(3)) in llm.generate_stream.call_args.args[0]
    assert stream.validation_warnings == []


def test_without_room_the_question_is_asked_alone(pipeline: RAGPipeline, llm: MagicMock) -> None:
    """The prompt for a first question has no heading for an empty conversation."""
    stream = pipeline.query_stream("And then?", history=chat(1, words=4000))
    list(stream)
    prompt = llm.generate_stream.call_args.args[0]
    assert FACT in prompt and "Previous conversation" not in prompt


def test_rewriting_fits_as_well(llm: MagicMock) -> None:
    QueryRewriter(llm).rewrite("And then?", chat(4, words=900))
    prompt = llm.generate.call_args.args[0]
    assert fits(prompt, 128)
    assert "question-4" in prompt and "And then?" in prompt


def test_nothing_to_rewrite_with_keeps_the_question(llm: MagicMock) -> None:
    """Without any conversation the model would make up what "then" means."""
    assert QueryRewriter(llm).rewrite("And then?", chat(1, words=4000)) == "And then?"
    llm.generate.assert_not_called()
