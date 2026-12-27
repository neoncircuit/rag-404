"""Tests for limiting a question to document types, with the real store and a fake model."""

from __future__ import annotations

import itertools
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.rag.chunker import Chunk
from src.rag.document_types import TypeFilter
from src.rag.pipeline import RAGPipeline
from src.rag.refusal import FILTERED_REFUSAL, LOW_CONFIDENCE_REFUSAL, without_refusals
from src.rag.vectorstore import ChromaVectorStore

QUESTION = "What did the court allow?"
STORED = {"ruling": "judgment", "comment": "article", "old": None, "gone": "no_longer_on_the_list"}
SWITCHES = [
    dict(zip(("use_hyde", "use_hybrid", "use_reranking"), values, strict=True))
    for values in itertools.product([False, True], repeat=3)
]


@pytest.fixture
def pipeline(tmp_path: Path) -> RAGPipeline:
    """Four documents that fit the question equally well, one of them without a type."""
    llm = MagicMock(model_name="fake", context_size=4096)
    llm.generate.return_value = "The court allowed the claim."
    llm.generate_stream.side_effect = lambda *args, **kwargs: iter(["The court allowed the claim."])
    llm.count_tokens.return_value = 1
    embedding = MagicMock(model_name="fake")
    embedding.embed_query.return_value = [1.0, 0.0]
    reranker = MagicMock(enabled=False)
    reranker.candidate_count.return_value = 20
    reranker.rerank.side_effect = lambda _query, results, top_n: results[:top_n]
    store = ChromaVectorStore(persist_directory=str(tmp_path / "chroma"))
    chunks = [
        Chunk(
            content=f"What did the court allow? {name} {part}",
            document_id=name,
            chunk_index=part,
            metadata={"filename": name, **({"document_type": kind} if kind else {})},
        )
        for name, kind in STORED.items()
        for part in range(3)
    ]
    store.add_documents(chunks, [[1.0, 0.01 * n] for n in range(len(chunks))])
    return RAGPipeline(llm, embedding, store, reranker=reranker)


def found(pipeline: RAGPipeline, **options: object) -> set[str]:
    """Documents that both answer paths used. They must agree."""
    response = pipeline.query(QUESTION, n_results=20, **options)
    stream = pipeline.query_stream(QUESTION, n_results=20, **options)
    assert "".join(stream) == response.answer
    names = [[item.chunk.document_id for item in sources] for sources in (response.sources, stream.sources)]
    assert names[0] == names[1]
    return set(names[0])


@pytest.mark.parametrize("switches", SWITCHES, ids=lambda item: "".join("01"[value] for value in item.values()))
def test_only_the_chosen_types_are_used(pipeline: RAGPipeline, switches: dict[str, bool]) -> None:
    """In every setup, because each search part needs the filter itself."""
    # Layer 2 passes on 5 passages only, so each type is asked for alone
    assert found(pipeline, document_types=["judgment"], **switches) == {"ruling"}
    assert found(pipeline, document_types=["article"], **switches) == {"comment"}
    assert found(pipeline, document_types=["unknown"], **switches) <= {"old", "gone"}
    assert found(pipeline, document_types=["judgment", "article"], **switches) <= {"ruling", "comment"}


@pytest.mark.parametrize("switches", SWITCHES, ids=lambda item: "".join("01"[value] for value in item.values()))
@pytest.mark.parametrize("chosen", [["contract"], []])
def test_nothing_in_the_types_is_refused_and_says_why(
    pipeline: RAGPipeline, switches: dict[str, bool], chosen: list[str]
) -> None:
    """Never answered from the other documents (AGENTS.md rule 6)."""
    assert found(pipeline, document_types=chosen, **switches) == set()
    stream = pipeline.query_stream(QUESTION, document_types=chosen, **switches)
    assert "".join(stream) == FILTERED_REFUSAL
    assert stream.refusal == "low_confidence"


def test_without_a_filter_everything_is_searched_as_before(pipeline: RAGPipeline) -> None:
    """And the usual refusal does not mention types."""
    asked = MagicMock(side_effect=pipeline._retriever.retrieve_with_threshold)
    pipeline._retriever.retrieve_with_threshold = asked
    assert found(pipeline)
    assert "where_filter" not in asked.call_args.kwargs or asked.call_args.kwargs["where_filter"] is None
    assert pipeline.query(QUESTION, min_confidence=1.1).answer == LOW_CONFIDENCE_REFUSAL


def test_a_filtered_refusal_stays_out_of_the_history() -> None:
    """The query rewriter could turn later questions back into it."""
    history = [{"role": "user", "content": "Why?"}, {"role": "assistant", "content": FILTERED_REFUSAL}]
    assert without_refusals(history) == []


def test_vector_and_keyword_rules_agree(pipeline: RAGPipeline) -> None:
    """They are written separately, so they are compared on all stored passages."""
    store = pipeline._vectorstore
    chunks = store.get_index_chunks()
    for chosen in (["judgment"], ["unknown"], ["unknown", "judgment"], ["article", "judgment"], ["contract"]):
        types = TypeFilter(chosen)
        by_store = store.query([1.0, 0.0], n_results=50, where_filter=types.where)["ids"]
        assert set(by_store) == {chunk.chunk_id for chunk in chunks if types.matches(chunk)}, chosen


def test_a_corrected_type_counts_from_the_next_question(pipeline: RAGPipeline) -> None:
    """Also for the keyword search, which keeps its own copy of the passages."""
    keywords_only = {"use_hybrid": True, "min_confidence": 1.1}  # Nothing passes the vector search
    assert found(pipeline, document_types=["judgment"], **keywords_only) == {"ruling"}
    pipeline._vectorstore.update_document_metadata("ruling", {"document_type": "article"})
    assert found(pipeline, document_types=["judgment"], **keywords_only) == set()
    assert "ruling" in found(pipeline, document_types=["article"], **keywords_only)
