"""
Error handling for the RAG system.
"""

from src.handlers.error_handler import (
    ContentSanitizationError,
    DocumentIngestionError,
    EmbeddingError,
    EvaluationError,
    GGUFValidationError,
    InsufficientMemoryError,
    JudgeBackendError,
    JudgeRateLimitError,
    JudgeUnavailableError,
    ModelLoadError,
    OllamaConnectionError,
    OutputValidationError,
    RAGSystemError,
    SecurityValidationError,
    VectorStoreError,
)

__all__ = [
    "RAGSystemError",
    "ModelLoadError",
    "InsufficientMemoryError",
    "GGUFValidationError",
    "EmbeddingError",
    "VectorStoreError",
    "DocumentIngestionError",
    "OllamaConnectionError",
    "EvaluationError",
    "JudgeBackendError",
    "JudgeRateLimitError",
    "JudgeUnavailableError",
    "SecurityValidationError",
    "ContentSanitizationError",
    "OutputValidationError",
]
