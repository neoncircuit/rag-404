"""Tests for the search step that both answer paths share. All parts are fakes."""

from __future__ import annotations

import inspect
from unittest.mock import MagicMock

import pytest

from src.rag.chunker import Chunk
from src.rag.passage_search import PassageSearch, SearchSwitches
from src.rag.pipeline import RAGPipeline
from src.rag.retriever import RetrievalResult


def result(page: int) -> RetrievalResult:
    """A found passage of its own page."""
    return RetrievalResult(chunk=Chunk(content=f"Page {page}", document_id="d", metadata={"page": page}), score=0.5)


OFF = SearchSwitches(use_hyde=False, use_hybrid=False, use_reranking=False)


@pytest.fixture
def search() -> PassageSearch:
    """Search whose parts say what they were asked."""
    retriever, keywords, hyde, reranker = MagicMock(), MagicMock(), MagicMock(), MagicMock()
    retriever.retrieve_with_threshold.return_value = [result(page=1), result(page=2)]
    keywords.retrieve.return_value = [result(page=3)]
    hyde.transform.return_value = "made-up answer"
    hyde.enabled = reranker.enabled = False
    reranker.candidate_count.return_value = 20
    reranker.rerank.side_effect = lambda _query, results, top_n: results[:top_n]
    names = MagicMock(find=lambda _question: [], search_text=lambda question: question)
    return PassageSearch(retriever, keywords, hyde, reranker, {"rrf_k": 10}, names)


def test_switches_follow_the_configuration_unless_given(search: PassageSearch) -> None:
    """None means that the caller does not care."""
    assert search.switches() == OFF
    search.hyde.enabled = search.reranker.enabled = search.hybrid_enabled = True
    assert search.switches() == SearchSwitches(True, True, True)
    assert search.switches(use_hyde=False, use_hybrid=False, use_reranking=False) == OFF


def test_everything_off_is_the_vector_search_only(search: PassageSearch) -> None:
    """The setup that Chat uses by default."""
    found = search.run("question", 5, 0.3, OFF)
    assert found == search.retriever.retrieve_with_threshold.return_value
    search.retriever.retrieve_with_threshold.assert_called_once_with(
        "question", min_score=0.3, max_results=5, where_filter=None
    )
    for part in (search.keywords.retrieve, search.hyde.transform, search.reranker.rerank):
        part.assert_not_called()


def test_only_the_vector_search_sees_the_made_up_answer(search: PassageSearch) -> None:
    """Keywords and the re-ranker need the words of the question."""
    search.run("question", 1, 0.3, SearchSwitches(True, True, True))
    search.retriever.retrieve_with_threshold.assert_called_once_with(
        "made-up answer", min_score=0.3, max_results=20, where_filter=None
    )
    search.keywords.retrieve.assert_called_once_with("question", n_results=20, keep=None)
    query, candidates = search.reranker.rerank.call_args.args
    assert query == "question"
    assert {item.chunk.metadata["page"] for item in candidates} == {1, 2, 3}
    assert search.reranker.rerank.call_args.kwargs == {"top_n": 1}


def test_nothing_found_is_not_reranked(search: PassageSearch) -> None:
    """The re-ranker would load its model for nothing."""
    search.retriever.retrieve_with_threshold.return_value = []
    assert search.run("question", 5, 0.3, SearchSwitches(False, False, True)) == []
    search.reranker.rerank.assert_not_called()


@pytest.mark.parametrize("path", [RAGPipeline.query, RAGPipeline._stream_answer])
def test_both_answer_paths_use_the_shared_step(path: object) -> None:
    """A second copy could drift apart again (AGENTS.md rule 5)."""
    source = inspect.getsource(path)
    assert "self._search.run(" in source
    assert "retrieve_with_threshold" not in source and "fuse_rrf" not in source


@pytest.mark.parametrize(("question", "searched"), [("When was A v B decided?", 2), ("When was it decided?", 1)])
def test_searches_with_the_title_if_nothing_fits_without_it(question: str, searched: int) -> None:
    """The date stands beside the title, and "When was decided?" leads nowhere."""
    retriever, title = MagicMock(), Chunk("A v B, 22 May 2007", metadata={"chunk_index": 0}, document_id="case")
    retriever.retrieve_with_threshold.side_effect = lambda query, **_options: (
        [RetrievalResult(title, 0.8)] if "A v B" in query else []
    )
    names = MagicMock(find=lambda _question: ["case"], search_text=lambda text: text.replace(" A v B", ""))
    search = PassageSearch(retriever, MagicMock(), MagicMock(), MagicMock(), {}, names)
    results = search.run(question, 5, 0.3, SearchSwitches(use_hybrid=False, use_reranking=False, use_hyde=False))
    assert [result.chunk.content for result in results] == ([title.content] if searched == 2 else [])
    assert retriever.retrieve_with_threshold.call_count == searched
