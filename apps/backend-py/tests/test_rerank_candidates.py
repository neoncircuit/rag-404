"""Tests for how many chunks the re-ranker can choose from."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.rag.chunker import Chunk
from src.rag.pipeline import RAGPipeline
from src.rag.reranker import CrossEncoderReranker
from src.rag.retriever import RetrievalResult
from src.rag.vectorstore import ChromaVectorStore

QUESTION = "What did the court allow?"
FACTS = "The court allowed the claim of the mother."
CHUNKS = 12


def _reranker(**settings: object) -> CrossEncoderReranker:
    """Re-ranker whose model prefers the chunk with the facts."""
    reranker = CrossEncoderReranker(config={"enabled": True, "max_candidates": 20, **settings})
    reranker._model = MagicMock()
    reranker._model.predict.side_effect = lambda pairs: [float(FACTS in text) for _, text in pairs]
    return reranker


def _results(count: int) -> list[RetrievalResult]:
    """Results in the order of a search."""
    return [RetrievalResult(Chunk(content=f"Text {n}.", chunk_id=str(n)), score=1 - n / 100) for n in range(count)]


@pytest.mark.parametrize(("limit", "wanted", "expected"), [(20, 5, 20), (3, 5, 5), (5, 5, 5)])
def test_candidate_count_is_never_below_the_wanted_number(limit: int, wanted: int, expected: int) -> None:
    """A low limit must not cost results."""
    reranker = _reranker(max_candidates=limit)
    assert reranker.candidate_count(wanted) == expected
    assert len(reranker.rerank(QUESTION, _results(20), top_n=wanted)) == wanted


def test_without_a_model_the_first_results_are_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    """The candidates must not all reach the prompt."""
    reranker = _reranker()
    reranker._model = None
    monkeypatch.setattr(reranker, "_load_model", lambda: None)
    results = _results(20)
    assert reranker.rerank(QUESTION, results, top_n=5) == results[:5]
    assert reranker.rerank(QUESTION, results) == results


@pytest.fixture
def pipeline(tmp_path: Path) -> RAGPipeline:
    """Pipeline where the chunk with the facts is the last one that both searches find."""
    llm = MagicMock(model_name="fake", context_size=4096)
    llm.generate.return_value = "The court allowed the claim."
    llm.generate_stream.side_effect = lambda *args, **kwargs: iter(["The court allowed the claim."])
    llm.count_tokens.return_value = 1
    embedding = MagicMock(model_name="fake")
    embedding.embed_query.return_value = [1.0, 0.0]
    store = ChromaVectorStore(persist_directory=str(tmp_path / "chroma"))
    texts = [f"What did the court allow? Part {n}." for n in range(CHUNKS - 1)] + [FACTS]
    chunks = [Chunk(content=text, document_id="doc", chunk_index=n) for n, text in enumerate(texts)]
    store.add_documents(chunks, [[1.0, n / 50] for n in range(CHUNKS)])
    built = RAGPipeline(llm, embedding, store)
    built._reranker = _reranker()
    return built


def _ask_both(pipeline: RAGPipeline, **options: bool) -> tuple[list[list[str]], list[tuple[int, int | None]]]:
    """Return the sources of both question paths, and how many chunks each asked the two searches for."""
    dense = MagicMock(side_effect=pipeline._retriever.retrieve_with_threshold)
    sparse = MagicMock(side_effect=pipeline._bm25.retrieve)
    pipeline._retriever.retrieve_with_threshold, pipeline._bm25.retrieve = dense, sparse
    response = pipeline.query(QUESTION, **options)
    stream = pipeline.query_stream(QUESTION, **options)
    assert "".join(stream) == response.answer
    sparse_calls = [call.kwargs["n_results"] for call in sparse.call_args_list] or [None, None]
    asked = list(zip([call.kwargs["max_results"] for call in dense.call_args_list], sparse_calls, strict=True))
    return [[source.chunk.content for source in sources] for sources in (response.sources, stream.sources)], asked


@pytest.mark.parametrize("use_hybrid", [True, False])
def test_reranker_can_bring_in_a_chunk_the_search_ranked_low(pipeline: RAGPipeline, use_hybrid: bool) -> None:
    """Both question paths fetch more chunks than the answer uses."""
    sources, asked = _ask_both(pipeline, use_reranking=True, use_hybrid=use_hybrid)
    assert asked == [(20, 20 if use_hybrid else None)] * 2
    for found in sources:
        assert found[0] == FACTS
        assert len(found) == 5


@pytest.mark.parametrize("use_hybrid", [True, False])
def test_without_reranking_nothing_changes(pipeline: RAGPipeline, use_hybrid: bool) -> None:
    """The searches fetch exactly what the answer uses."""
    sources, asked = _ask_both(pipeline, use_reranking=False, use_hybrid=use_hybrid)
    assert asked == [(5, 5 if use_hybrid else None)] * 2
    for found in sources:
        assert FACTS not in found
        assert len(found) == 5
