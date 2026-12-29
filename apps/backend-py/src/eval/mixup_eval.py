"""
Counts answers that mix up facts of different documents.
"""

import json
import re
from collections.abc import Callable, Iterable
from pathlib import Path

from src.rag.document_types import correct_type
from src.rag.pipeline import RAGPipeline
from src.rag.vectorstore import ChromaVectorStore

# Real documents, and made-up patient records. Paths below ``data/``
DOCUMENTS = {
    "legal": [
        "samples/[2007] SGHC 77.pdf",
        "samples/[2001] SGHC 361.pdf",
        "samples/Arms Offences Act.pdf",
        "samples/1487-1994-sjls-jul-171.pdf",
    ],
    "cases": [
        "samples/[1972] SGCA 5.pdf",
        "samples/[2001] SGHC 357.pdf",
        "samples/[2001] SGHC 361.pdf",
        "samples/[2005] SGHC 154.pdf",
        "samples/[2006] SGHC 9.pdf",
        "samples/[2007] SGHC 77.pdf",
        "samples/Arms Offences Act.pdf",
        "samples/1487-1994-sjls-jul-171.pdf",
    ],
    "medical": [
        "samples/fda-norvasc-2017.pdf",
        "samples/fda-glucophage-2018.pdf",
        "samples/cdc-latent-tb-2020.pdf",
        "samples/cdc-hepatitis-b-2023.pdf",
    ],
    "patients": [
        "eval/document_types/discharge_summary.txt",
        "eval/document_types/family_clinic_notes.txt",
        "eval/document_types/referral_letter.txt",
        "eval/document_types/hip_replacement_operation.txt",
        "eval/document_types/appendix_operation.txt",
    ],
}


def read_questions(path: Path, use: str) -> list[dict]:
    """
    Read the questions for one use.

    Args:
        path: File with one question per line.
        use: ``try`` for adjusting the wording, ``measure`` for the result, ``confirm`` for a second result
            after a change that the first one suggested.

    Returns:
        Questions with this use.
    """
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [row for row in rows if row["use"] == use]


def read_labels(path: Path) -> dict[str, str]:
    """
    Read the document types that a person gave.

    Args:
        path: File with one labelled document per line.

    Returns:
        Type of each document. The key is its path below ``data/``.
    """
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return {("eval/document_types/" if row["made_up"] else "samples/") + row["file"]: row["type"] for row in rows}


def add_documents(
    pipeline: RAGPipeline, store: ChromaVectorStore, data: Path, names: Iterable[str], labels: dict[str, str]
) -> None:
    """
    Add documents and store the types that a person gave.

    Args:
        pipeline: Pipeline with an empty store.
        store: The same store.
        data: The ``data/`` folder.
        names: Paths below it.
        labels: From ``read_labels()``. A document without one stays unlabelled.
    """
    for name in names:
        pipeline.ingest(str(data / name), original_name=Path(name).name)
    types = {Path(name).name: label for name, label in labels.items()}
    for document in store.list_documents():
        if document["filename"] in types:
            correct_type(store, document["document_id"], types[document["filename"]])


def score(row: dict, answer: str) -> dict[str, bool]:
    """
    Compare one answer with the facts of its question.

    Args:
        row: Question with ``expected`` (all must appear) and ``foreign`` (facts of another document).
            Both are patterns.
        answer: Text of the answer.

    Returns:
        ``mixed`` if it has a foreign fact, and ``right`` if it has all expected facts and no foreign one.
    """
    text = " ".join(answer.split())
    # Names are matched with their capitals only when the pattern is a single letter, such as the accused "Z"
    mixed = any(re.search(item, text, 0 if item == r"\bZ\b" else re.IGNORECASE) for item in row["foreign"])
    return {
        "mixed": mixed,
        "right": not mixed and all(re.search(item, text, re.IGNORECASE) for item in row["expected"]),
    }


def measure(rows: list[dict], ask: Callable[[dict], tuple[str, list[str]]], runs: int) -> list[dict]:
    """
    Ask every question several times.

    Args:
        rows: Questions.
        ask: Gets a question and returns the answer and the file name that each passage came from.
        runs: How often to ask each question.

    Returns:
        The rows, each with its ``answers``.
    """
    results = []
    for row in rows:
        answers = []
        for _ in range(runs):
            answer, passages = ask(row)
            found = any(name in passages for name in row.get("source", "").split("|"))
            answers.append(
                {
                    "text": answer,
                    "passages": passages,
                    "documents": len(set(passages)),
                    "found": found,
                    **score(row, answer),
                }
            )
        results.append({**row, "answers": answers})
    return results


def summarize(results: list[dict]) -> list[dict[str, int]]:
    """
    Count per run. Questions that need two documents, and questions whose answer
    is in a document of another type, are counted apart, because a remedy could harm them.

    Args:
        results: Rows from ``measure()``.

    Returns:
        One dictionary of counts for each run.
    """
    one = [row for row in results if row["kind"] == "one"]
    both = [row for row in results if row["kind"] == "both"]
    elsewhere = [row for row in results if row["kind"] == "elsewhere"]
    return [
        {
            "questions": len(one),
            "mixed": sum(row["answers"][run]["mixed"] for row in one),
            "right": sum(row["answers"][run]["right"] for row in one),
            "questions_on_both": len(both),
            "right_on_both": sum(row["answers"][run]["right"] for row in both),
            "found": sum(row["answers"][run]["found"] for row in one),
            "questions_elsewhere": len(elsewhere),
            "right_elsewhere": sum(row["answers"][run]["right"] for row in elsewhere),
            "several_documents": sum(row["answers"][run]["documents"] > 1 for row in results),
        }
        for run in range(len(results[0]["answers"]))
    ]
