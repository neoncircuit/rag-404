"""Tests for telling the model which passages belong to the same document."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from config import get_model_config
from src.rag.chunker import Chunk
from src.rag.document_marks import DocumentMarks
from src.rag.pipeline import RAGPipeline
from src.rag.retriever import RetrievalResult
from src.rag.vectorstore import ChromaVectorStore

RULE = "Keep {count} documents apart."


OPENINGS = {"a": 'The "first"\n case', "b": "The second case", "c": "The second case"}


def results(*documents: str) -> list[RetrievalResult]:
    """One passage for each name."""
    return [RetrievalResult(Chunk(content=f"text {n}", document_id=name), 0.9) for n, name in enumerate(documents)]


def marks(enabled: bool = True, characters: int = 150, keep: bool = True) -> DocumentMarks:
    """Marks with a short rule and a store of three documents."""
    store = MagicMock()
    store.get_index_chunks.side_effect = lambda name: [Chunk(OPENINGS[name], document_id=name), Chunk("Later text")]
    layer2 = MagicMock(filter_results=lambda found: found if keep else [])
    return DocumentMarks(store, layer2, {"enabled": enabled, "characters": characters}, RULE)


def test_shipped_config_has_marks_on() -> None:
    """James turned them on after the measurement in docs/evaluation.md, against the usual default of rule 4."""
    assert get_model_config()["advanced_rag"]["document_marks"]["enabled"] is True


def test_a_passage_names_the_start_of_its_document() -> None:
    """On one line and without quotes, so the text cannot end its own quotation."""
    first, second = (
        "(from the document that begins \"The 'first' case\")",
        '(from the document that begins "The second case")',
    )
    assert marks().names(results("a", "b", "a")) == [first, second, first]
    assert marks(characters=3).names(results("a", "b"))[0].startswith('(from the document that begins "The"')


def test_documents_that_begin_alike_stay_apart() -> None:
    """Two forms with the same letterhead are not one document."""
    names = marks().names(results("b", "c", "b"))
    assert names[0] == names[2] != names[1]


def test_text_that_layer_2_drops_is_not_shown() -> None:
    """The first words are document text like any passage (AGENTS.md rule 5)."""
    names = marks(keep=False).names(results("a", "b"))
    assert "case" not in "".join(names)
    assert names[0] != names[1]


@pytest.mark.parametrize("found", [[], ["a"], ["a", "a"]])
def test_one_document_needs_no_marks(found: list[str]) -> None:
    """There is nothing to keep apart, so the prompt stays as it was."""
    assert marks().names(results(*found)) is None
    assert marks().add_rule("context", None) == "context"


def test_off_changes_nothing() -> None:
    """Also with several documents."""
    assert marks(enabled=False).names(results("a", "b")) is None


def test_the_rule_names_the_number_of_documents() -> None:
    """After the context, so it is not part of the untrusted text."""
    names = marks().names(results("a", "b", "a"))
    assert marks().add_rule("<context>", names) == "<context>\n\nKeep 2 documents apart."


@pytest.fixture
def pipeline(tmp_path: Path) -> RAGPipeline:
    """Two documents that fit every question."""
    llm = MagicMock(model_name="fake", context_size=4096)
    llm.generate.return_value = "Answer."
    llm.generate_stream.side_effect = lambda *args, **kwargs: iter(["Answer."])
    llm.count_tokens.return_value = 1
    embedding = MagicMock(model_name="fake")
    embedding.embed_query.return_value = [1.0, 0.0]
    store = ChromaVectorStore(persist_directory=str(tmp_path / "chroma"))
    chunks = [Chunk(content=f"Fact {name}.", document_id=name, chunk_index=0) for name in ("one", "two")]
    store.add_documents(chunks, [[1.0, 0.0], [1.0, 0.1]])
    return RAGPipeline(llm, embedding, store, reranker=MagicMock(enabled=False))


@pytest.mark.parametrize("enabled", [True, False])
@pytest.mark.parametrize(
    "history", [None, [{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Yes"}]]
)
def test_both_paths_send_the_same_prompt(pipeline: RAGPipeline, enabled: bool, history: list[dict] | None) -> None:
    """With and without marks, for first and later questions."""
    pipeline._marks = DocumentMarks(pipeline._vectorstore, pipeline._retrieval_filter, {"enabled": enabled}, RULE)
    pipeline._rewriter = MagicMock(rewrite=lambda question, _history: question)
    pipeline.query("What?", history=history)
    list(pipeline.query_stream("What?", history=history))
    prompt = pipeline._llm.generate.call_args.args[0]
    assert prompt == pipeline._llm.generate_stream.call_args.args[0]
    assert ('[1] (from the document that begins "Fact one.")\nFact one.' in prompt) is enabled
    assert ('[2] (from the document that begins "Fact two.")\nFact two.' in prompt) is enabled
    assert ("[1]\nFact one." in prompt) is not enabled
    end = prompt.index("</retrieved_content>")
    assert (prompt.find("Keep 2 documents apart.") > end) is enabled
