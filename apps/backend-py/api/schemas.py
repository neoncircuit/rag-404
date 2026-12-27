"""
Request models and limits for the API.
"""

from typing import Annotated, Any, Literal, get_args

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from src.rag.document_types import type_names

Domain = Literal["default", "legal", "medical"]

MAX_QUESTION_CHARS = 1000
MAX_HISTORY_ITEMS = 20
MAX_HISTORY_ITEM_CHARS = 20_000
UPLOAD_TYPES = (".pdf", ".txt", ".md", ".docx")

# Default, lowest and highest value of each number setting
RANGES: dict[str, dict[str, float]] = {
    "temperature": {"default": 0.2, "min": 0, "max": 1.5},
    "max_tokens": {"default": 512, "min": 64, "max": 2048},
    "n_results": {"default": 5, "min": 1, "max": 20},
    "min_confidence": {"default": 0.3, "min": 0, "max": 1},
}


def _ranged(name: str) -> Any:  # Any: the result is assigned to float and int fields, as with Field()
    """
    Build a field from ``RANGES``.

    Args:
        name: Setting name.

    Returns:
        Pydantic field with its default and limits.
    """
    limits = RANGES[name]
    return Field(default=limits["default"], ge=limits["min"], le=limits["max"])


# Strict, because a guess such as "false" or 0 could switch the check off. None follows the configuration
GUARD_VALUE: Any = Field(default=None, strict=True)  # Any: as in _ranged()


def _known_type(name: str) -> str:
    """
    Accept only a type from the configured list.
    """
    if name not in type_names():
        raise ValueError("no such document type")
    return name


DocumentType = Annotated[str, AfterValidator(_known_type)]


class StrictModel(BaseModel):
    """
    Base model that rejects unknown fields.
    """

    model_config = ConfigDict(extra="forbid")


class HistoryItem(StrictModel):
    """
    One earlier message. An answer may be empty if the model returned no text.
    """

    role: Literal["user", "assistant"]
    content: str = Field(max_length=MAX_HISTORY_ITEM_CHARS)


class ChatSettings(StrictModel):
    """
    Options for one question.
    """

    domain: Domain = "default"
    temperature: float = _ranged("temperature")
    max_tokens: int = _ranged("max_tokens")
    n_results: int = _ranged("n_results")
    min_confidence: float = _ranged("min_confidence")
    refuse_injection: bool | None = GUARD_VALUE
    # None searches all documents
    document_types: list[DocumentType] | None = Field(default=None, min_length=1, max_length=50)


class ChatRequest(StrictModel):
    """
    One question with the conversation before it.
    """

    # The pattern rejects a question made only of spaces
    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARS, pattern=r"\S")
    history: list[HistoryItem] = Field(default_factory=list, max_length=MAX_HISTORY_ITEMS)
    settings: ChatSettings = Field(default_factory=ChatSettings)


class CompareRequest(StrictModel):
    """
    One question for one evaluated setup. No setting of the answer can be changed, so it is as it was measured.
    """

    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARS, pattern=r"\S")
    setup: Literal["basic", "full"]
    domain: Domain = "default"
    refuse_injection: bool | None = GUARD_VALUE


class TypeRequest(StrictModel):
    """
    Type for a stored document.
    """

    type: DocumentType


class NameRequest(StrictModel):
    """
    Name of an existing collection or model.
    """

    name: str = Field(min_length=1, max_length=512)


class NewCollection(StrictModel):
    """
    Name of a new collection, within the rules of Chroma.
    """

    name: str = Field(min_length=3, max_length=63, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*[a-zA-Z0-9]$")


def describe_settings(upload_mb: int, max_chunks: int | None = None, guard: bool | None = None) -> dict:
    """
    List defaults and limits, so the page does not repeat them.

    Args:
        upload_mb: Largest accepted upload in megabytes.
        max_chunks: Most chunks that safety layer 2 passes on, or None if it does not filter.
        guard: Whether the question guard is on by default, or None if it cannot be used.

    Returns:
        Body of ``GET /api/settings``.
    """
    n_results = RANGES["n_results"]
    if max_chunks is not None:
        # More could be asked for, but would change nothing
        highest = max(n_results["min"], min(n_results["max"], max_chunks))
        n_results = {**n_results, "max": highest, "default": min(n_results["default"], highest)}
    return {
        "domain": {"default": "default", "options": list(get_args(Domain))},
        **RANGES,
        "n_results": n_results,
        "refuse_injection": guard,
        "limits": {
            "question_chars": MAX_QUESTION_CHARS,
            "history_items": MAX_HISTORY_ITEMS,
            "history_item_chars": MAX_HISTORY_ITEM_CHARS,
            "upload_mb": upload_mb,
            "upload_types": list(UPLOAD_TYPES),
        },
    }
