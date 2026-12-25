"""
Custom exceptions and error handling for the RAG system.
"""


class RAGSystemError(Exception):
    """
    Base exception for all RAG system errors.
    """


class InvalidArgumentError(RAGSystemError):
    """
    Raised when a function receives an invalid argument value.

    Args:
        param: Name of the invalid parameter.
        reason: Description of why the value is invalid.
    """

    def __init__(self, param: str, reason: str = ""):
        self.param = param
        self.reason = reason
        msg = f"Invalid argument: {param}"
        if reason:
            msg += f" - {reason}"
        super().__init__(msg)


class ModelLoadError(RAGSystemError):
    """
    Raised when a model fails to load.

    Args:
        model_path: Path to the model that failed to load.
        reason: Optional description of why the load failed.
    """

    def __init__(self, model_path: str, reason: str = ""):
        self.model_path = model_path
        self.reason = reason
        msg = f"Failed to load model: {model_path}"
        if reason:
            msg += f" - {reason}"
        super().__init__(msg)


class InsufficientMemoryError(RAGSystemError):
    """
    Raised when there is not enough memory to load a model or process data.

    Args:
        required_mb: Amount of memory required in megabytes.
        available_mb: Amount of memory available in megabytes.
    """

    def __init__(self, required_mb: float, available_mb: float):
        self.required_mb = required_mb
        self.available_mb = available_mb
        super().__init__(f"Insufficient memory: {required_mb:.0f}MB required, {available_mb:.0f}MB available")


class GGUFValidationError(RAGSystemError):
    """
    Raised when a GGUF file is invalid or corrupted.

    Args:
        file_path: Path to the invalid GGUF file.
        reason: Optional description of the validation failure.
    """

    def __init__(self, file_path: str, reason: str = ""):
        self.file_path = file_path
        self.reason = reason
        msg = f"Invalid GGUF file: {file_path}"
        if reason:
            msg += f" - {reason}"
        super().__init__(msg)


class EmbeddingError(RAGSystemError):
    """
    Raised when embedding generation fails.

    Args:
        reason: Optional description of why embedding generation failed.
    """

    def __init__(self, reason: str = ""):
        msg = "Embedding generation failed"
        if reason:
            msg += f": {reason}"
        super().__init__(msg)


class VectorStoreError(RAGSystemError):
    """
    Raised when vector store operations fail.

    Args:
        operation: The vector store operation that failed.
        reason: Optional description of why the operation failed.
    """

    def __init__(self, operation: str, reason: str = ""):
        self.operation = operation
        self.reason = reason
        msg = f"Vector store error during {operation}"
        if reason:
            msg += f": {reason}"
        super().__init__(msg)


class CollectionChangedError(RAGSystemError):
    """
    Raised when a request names another collection than the open one.
    """

    def __init__(self) -> None:
        super().__init__("The request names a collection that is not open")


class DocumentIngestionError(RAGSystemError):
    """
    Raised when document loading or processing fails.

    Args:
        file_path: Path to the document that failed to ingest.
        reason: Optional description of why ingestion failed.
    """

    def __init__(self, file_path: str, reason: str = ""):
        self.file_path = file_path
        self.reason = reason
        msg = f"Failed to ingest document: {file_path}"
        if reason:
            msg += f" - {reason}"
        super().__init__(msg)


class OllamaConnectionError(RAGSystemError):
    """
    Raised when unable to connect to the Ollama server.

    Args:
        host: The Ollama server host that could not be reached.
        reason: Optional description of the connection failure.
    """

    def __init__(self, host: str, reason: str = ""):
        self.host = host
        self.reason = reason
        msg = f"Cannot connect to Ollama at {host}"
        if reason:
            msg += f" - {reason}"
        msg += ". Is Ollama running? Start it with: ollama serve"
        super().__init__(msg)


class EvaluationError(RAGSystemError):
    """
    Raised when evaluation pipeline operations fail.

    Args:
        operation: The evaluation operation that failed.
        reason: Optional description of why the operation failed.
    """

    def __init__(self, operation: str, reason: str = ""):
        self.operation = operation
        self.reason = reason
        msg = f"Evaluation error during {operation}"
        if reason:
            msg += f": {reason}"
        super().__init__(msg)


class DemoError(RAGSystemError):
    """
    Raised when the app cannot be made ready for a demo.
    """


class JudgeBackendError(RAGSystemError):
    """
    Raised when a judge backend fails to score a response.

    Args:
        backend: The judge backend that failed (e.g., "ollama", "gemini").
        reason: Optional description of the failure.
    """

    def __init__(self, backend: str, reason: str = ""):
        self.backend = backend
        self.reason = reason
        msg = f"Judge backend '{backend}' failed"
        if reason:
            msg += f": {reason}"
        super().__init__(msg)


class JudgeRateLimitError(JudgeBackendError):
    """
    Raised when a judge backend receives a rate-limit response.

    Args:
        backend: The judge backend that was rate limited.
        reason: Optional description of the failure.
    """


class JudgeUnavailableError(JudgeBackendError):
    """
    Raised when a judge service is overloaded or down for the moment.

    Args:
        backend: The judge backend that did not answer.
        reason: Optional description of the failure.
    """


class SecurityValidationError(RAGSystemError):
    """
    Raised when content fails security validation.

    Args:
        layer: Which defense layer detected the issue (e.g., "ingestion", "retrieval", "output").
        reason: Description of the security concern.
        content_snippet: Optional truncated snippet of the flagged content.
    """

    def __init__(self, layer: str, reason: str, content_snippet: str = ""):
        self.layer = layer
        self.reason = reason
        self.content_snippet = content_snippet
        msg = f"Security validation failed at {layer} layer"
        if reason:
            msg += f": {reason}"
        super().__init__(msg)


class ContentSanitizationError(RAGSystemError):
    """
    Raised when content cannot be safely sanitized.

    Args:
        source: The file path or chunk ID of the problematic content.
        reason: Description of why sanitization failed.
    """

    def __init__(self, source: str, reason: str = ""):
        self.source = source
        self.reason = reason
        msg = f"Content sanitization failed for: {source}"
        if reason:
            msg += f" - {reason}"
        super().__init__(msg)


class OutputValidationError(RAGSystemError):
    """
    Raised when generated output shows signs of injection influence.

    Args:
        reason: Description of the suspicious output behavior.
        severity: "low", "medium", or "high" based on confidence.
    """

    def __init__(self, reason: str, severity: str = "medium"):
        self.reason = reason
        self.severity = severity
        super().__init__(f"Output validation ({severity}): {reason}")
