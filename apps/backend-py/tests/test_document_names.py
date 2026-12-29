"""Tests for finding the documents that a question names."""

from __future__ import annotations

import itertools
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from config import get_model_config
from src.rag.chunker import Chunk
from src.rag.document_marks import DocumentMarks
from src.rag.document_names import DocumentNames
from src.rag.pipeline import RAGPipeline
from src.rag.refusal import LOW_CONFIDENCE_REFUSAL
from src.rag.vectorstore import ChromaVectorStore

ON = {"enabled": True}
OPENINGS = {
    "tan": ("a.pdf", "Public Prosecutor v Tan Chor Jin\n[2007] SGHC 77\nCase Number : CC 30/2006"),
    "ler": ("b.pdf", "Public Prosecutor v Anthony Ler Wee Teang and Another [2001] SGHC 361"),
    "wan": ("c.pdf", "Public Prosecutor v Wan Kamil bin Md Shafian and Others [2001] SGHC 357"),
    "wong": (
        "d.pdf",
        "IN THE COURT OF APPEAL [1972] SGCA 5 Law Reports. Wong Mimi and Another v Public Prosecutor [1972] SGCA 5",
    ),
    "act": ("Arms Offences Act.pdf", "THE STATUTES OF THE REPUBLIC OF SINGAPORE"),
    "essay": ("essay_1.txt", "NERVOUS SHOCK Pang Koi Fa v Lim Djoe Phing allowed a claim. Lau v PP [2000] 2 SLR 628."),
    "scan": ("[1999] SGHC 12.pdf", "Unreadable title"),
}


def names(config: dict | None = None) -> DocumentNames:
    """Names of the documents above."""
    chunks = [Chunk(text, {"filename": file}, document_id=key) for key, (file, text) in OPENINGS.items()]
    store = MagicMock(keyword_index_version=("c", 1, 7))
    store.get_index_chunks.return_value = chunks
    return DocumentNames(store, ON if config is None else config)


def test_shipped_config_is_on() -> None:
    """James turned it on after the measurement in docs/evaluation.md, against the usual default of rule 4."""
    assert get_model_config()["advanced_rag"]["named_documents"]["enabled"] is True


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("In Public Prosecutor v Tan Chor Jin, who was killed?", ["tan"]),
        ("in pp v tan chor jin who was killed", ["tan"]),
        ("What was Tan Chor Jin's defence?", ["tan"]),
        ("Did Tan Chor Jin have a lawyer?", ["tan"]),
        ("What sentence did Anthony Ler receive?", ["ler"]),
        ("What did Wan Kamil say?", ["wan"]),
        ("Who testified against Mimi Wong?", ["wong"]),
        ("In [2001] SGHC 357, who was killed?", ["wan"]),
        ("What does 2001 sghc 361 say?", ["ler"]),
        ("Who was killed in [1999] SGHC 12?", ["scan"]),
        ("Compare the Tan Chor Jin case and the Wan Kamil case.", ["tan", "wan"]),
        ("Which section of the Arms Offences Act did Tan Chor Jin break?", ["tan"]),
        # Not names of a stored document
        ("What did the Public Prosecutor say?", []),
        ("Who is John Tan Chor Yong?", []),
        ("Did Wong and Another appeal?", []),
        ("What did Tan say about Jin?", []),
        # An act is named in many documents, so its name does not say where the answer is
        ("Who was convicted under the Arms Offences Act?", []),
        ("What does [2006] SGHC 9 say?", []),
        ("What was decided in Pang Koi Fa v Lim Djoe Phing?", []),
        ("", []),
    ],
)
def test_finds_the_documents_that_a_question_names(question: str, expected: list[str]) -> None:
    """By title, citation or short name, but not by a name that only looks alike."""
    assert names().find(question) == expected


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("In Public Prosecutor v Tan Chor Jin, who was killed?", "who was killed?"),
        ("Who was killed in Public Prosecutor v Tan Chor Jin [2007] SGHC 77?", "Who was killed?"),
        ("In [2001] SGHC 357: who was killed?", "who was killed?"),
        # A name inside the question is part of it
        ("What did Tan Chor Jin say?", "What did Tan Chor Jin say?"),
        # Another case stays, because the question is about it
        ("In PP v Tan Chor Jin, why was Lau v Lim cited?", "why was Lau v Lim cited?"),
        # Too little would be left
        ("Summarise PP v Tan Chor Jin", "Summarise PP v Tan Chor Jin"),
        # Several documents need their names
        (
            "Who died in PP v Tan Chor Jin and in PP v Wan Kamil?",
            "Who died in PP v Tan Chor Jin and in PP v Wan Kamil?",
        ),
        ("Who was killed?", "Who was killed?"),
    ],
)
def test_searches_without_the_title(question: str, expected: str) -> None:
    """The title leads the search to the first page instead of the answer."""
    assert names().search_text(question) == expected


def test_off_finds_nothing_and_reads_nothing() -> None:
    """The search stays as it was."""
    off = names({"enabled": False})
    question = "In Public Prosecutor v Tan Chor Jin, who was killed?"
    assert off.find(question) == []
    assert off.search_text(question) == question
    off._store.get_index_chunks.assert_not_called()


def test_names_are_read_again_only_after_a_change() -> None:
    """Reading a large collection for every question would be slow."""
    known = names()
    known.find("Tan Chor Jin?")
    known.find("Wan Kamil?")
    assert known._store.get_index_chunks.call_count == 1
    known._store.keyword_index_version = ("c", 2, 0)
    known._store.get_index_chunks.return_value = []
    assert known.find("Tan Chor Jin?") == []


SWITCHES = [
    dict(zip(("use_hyde", "use_hybrid", "use_reranking"), values, strict=True))
    for values in itertools.product([False, True], repeat=3)
]


@pytest.fixture
def pipeline(tmp_path: Path) -> RAGPipeline:
    """Two judgments and an act that fit every question equally well."""
    llm = MagicMock(model_name="fake", context_size=4096)
    llm.generate.return_value = "An answer."
    llm.generate_stream.side_effect = lambda *args, **kwargs: iter(["An answer."])
    llm.count_tokens.return_value = 1
    embedding = MagicMock(model_name="fake")
    embedding.embed_query.return_value = [1.0, 0.0]
    reranker = MagicMock(enabled=False)
    reranker.candidate_count.return_value = 20
    reranker.rerank.side_effect = lambda _query, results, top_n: results[:top_n]
    store = ChromaVectorStore(persist_directory=str(tmp_path / "chroma"))
    chunks = [
        Chunk(text if part == 0 else f"Fact {part}.", {"filename": file, "document_type": kind}, key, chunk_index=part)
        for key, kind in (("tan", "judgment"), ("wan", "judgment"), ("act", "legislation"))
        for file, text in [OPENINGS[key]]
        for part in range(3)
    ]
    store.add_documents(chunks, [[1.0, 0.01 * n] for n in range(len(chunks))])
    made = RAGPipeline(llm, embedding, store, reranker=reranker)
    made._names = DocumentNames(store, ON)
    made._search.names = made._names
    made._marks = DocumentMarks(store, made._retrieval_filter, {"enabled": True}, "Rule for {count}.", made._names)
    return made


def found(pipeline: RAGPipeline, question: str, **options: object) -> set[str]:
    """Documents that both answer paths used. They and the prompts must agree."""
    response = pipeline.query(question, n_results=20, **options)
    # The made-up answer of HyDE is another call, so the prompt is read before the second path starts
    prompt = pipeline._llm.generate.call_args and pipeline._llm.generate.call_args.args[0]
    stream = pipeline.query_stream(question, n_results=20, **options)
    assert "".join(stream) == response.answer
    sources = [[item.chunk.document_id for item in part] for part in (response.sources, stream.sources)]
    assert sources[0] == sources[1]
    if sources[0]:
        assert prompt == pipeline._llm.generate_stream.call_args.args[0]
    return set(sources[0])


@pytest.mark.parametrize("switches", SWITCHES, ids=lambda item: "".join("01"[value] for value in item.values()))
def test_only_the_named_document_is_searched(pipeline: RAGPipeline, switches: dict[str, bool]) -> None:
    """In every setup and on both answer paths (AGENTS.md rule 5)."""
    assert found(pipeline, "In PP v Wan Kamil bin Md Shafian, who was killed?", **switches) == {"wan"}
    assert found(pipeline, "Compare Tan Chor Jin with Wan Kamil.", **switches) <= {"tan", "wan"}


def test_the_start_of_each_named_document_is_always_read(pipeline: RAGPipeline) -> None:
    """The judge and the lawyers stand only there, and the question without the title does not lead there."""
    near, far = [1.0, 0.0], [0.0, 1.0]
    chunks = [Chunk(f"Later {n}", document_id="long", chunk_index=n) for n in range(1, 9)]
    title = Chunk("Public Prosecutor v Goh Ah Seng [2010] SGHC 5 Coram : Rajah J", document_id="long", chunk_index=0)
    pipeline._vectorstore.add_documents([title, *chunks], [far, *[near] * 8])
    for path in (pipeline.query, pipeline.query_stream):
        answer = path("In PP v Goh Ah Seng, who was the judge?")
        list(answer) if path == pipeline.query_stream else None
        assert [item.chunk.metadata["chunk_index"] for item in answer.sources].count(0) == 1
        assert len(answer.sources) == 5
        assert answer.sources[-1].chunk.content.startswith("Public Prosecutor v Goh")
    # Alone it is no evidence (rule 6)
    assert pipeline.query("In PP v Goh Ah Seng, who was the judge?", min_confidence=1.1).sources == []


def test_the_type_filter_still_holds(pipeline: RAGPipeline) -> None:
    """Both limits apply. Nothing left means a refusal, not an answer from another document (rule 6)."""
    question = "In PP v Wan Kamil bin Md Shafian, who was killed?"
    assert found(pipeline, question, document_types=["judgment"]) == {"wan"}
    assert found(pipeline, question, document_types=["legislation"]) == set()


def test_nothing_close_enough_in_the_named_document_is_refused(pipeline: RAGPipeline) -> None:
    """Also when another document would fit (rule 6)."""
    question = "In PP v Wan Kamil bin Md Shafian, who was killed?"
    assert pipeline.query(question, min_confidence=1.1).answer == LOW_CONFIDENCE_REFUSAL


def test_the_model_learns_which_document_the_passages_are_from(pipeline: RAGPipeline) -> None:
    """Else it says that they have nothing about the named case. The full question is asked."""
    pipeline.query("In PP v Wan Kamil bin Md Shafian, who was killed?")
    prompt = pipeline._llm.generate.call_args.args[0]
    assert '(from the document that begins "Public Prosecutor v Wan Kamil' in prompt
    assert "In PP v Wan Kamil bin Md Shafian, who was killed?" in prompt
    assert "Rule for" not in prompt
    pipeline._embedding.embed_query.assert_called_with("who was killed?")


def test_off_searches_everything_with_the_whole_question(pipeline: RAGPipeline) -> None:
    """The shipped setting changes no search and no prompt."""
    pipeline._search.names = DocumentNames(pipeline._vectorstore, {"enabled": False})
    question = "In PP v Wan Kamil bin Md Shafian, who was killed?"
    assert len(found(pipeline, question)) > 1
    pipeline._embedding.embed_query.assert_called_with(question)
