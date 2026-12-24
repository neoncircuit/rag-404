"""Page-level retrieval keys and metrics for golden-set evaluation."""

from __future__ import annotations

from pathlib import Path

from src.eval.data_models import EvaluationSample
from src.eval.retrieval_metrics import compute_retrieval_metrics
from src.rag.retriever import RetrievalResult

TOP_K = 5


def page_key(source: str, page: int) -> str:
    """
    Build the key that identifies one page of one document.

    Args:
        source: File name or full path of the document.
        page: Page number reported by the document loader.

    Returns:
        Key in the form ``<file name>#<page>``.
    """
    return f"{Path(source).name}#{page}"


def retrieved_pages(sources: list[RetrievalResult]) -> list[dict]:
    """
    Convert retrieved chunks to page keys in rank order.

    Args:
        sources: Retrieval results returned by the pipeline.

    Returns:
        One dict per chunk with ``page_key``, ``score`` and ``text``.
    """
    return [
        {
            "page_key": page_key(str(item.chunk.metadata["source"]), item.chunk.metadata["page"]),
            "score": float(item.score),
            "text": item.chunk.content,
        }
        for item in sources
    ]


def page_retrieval_metrics(row: dict, ranked: list[dict], k: int = TOP_K) -> dict | None:
    """
    Score retrieval by page, counting each retrieved page once.

    Args:
        row: Golden set row.
        ranked: Output of ``retrieved_pages``.
        k: Number of ranks to score.

    Returns:
        Metric values, or None when the row has no relevant pages.
    """
    relevant = {page_key(item["source"], item["page"]) for item in row["relevant"]}
    if not relevant:
        return None
    unique_pages = list(dict.fromkeys(item["page_key"] for item in ranked))
    sample = EvaluationSample(query=row["query"], retrieved_chunk_ids=unique_pages, relevant_chunk_ids=relevant)
    return compute_retrieval_metrics(sample, k=k)
