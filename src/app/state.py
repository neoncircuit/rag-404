"""
Streamlit session state management.

Handles model loading, conversation history, and settings persistence
across Streamlit reruns. Models are loaded only once and cached in
session state to avoid 30-second reload on every interaction.
"""

import streamlit as st

from config import get_model_config
from src.llm.embedding_client import LocalEmbeddingClient
from src.llm.utils import create_client
from src.rag.evaluator import RAGEvaluator
from src.rag.pipeline import RAGPipeline
from src.rag.vectorstore import ChromaVectorStore


def initialize_session() -> None:
    """
    Set up Streamlit session state with defaults.

    Call this at the start of the app. Safe to call multiple times.
    """
    defaults = {
        "messages": [],
        "pipeline": None,
        "llm_client": None,
        "embedding_client": None,
        "vectorstore": None,
        "model_loaded": False,
        "evaluator": None,
        "settings": {
            "temperature": 0.2,
            "max_tokens": 512,
            "n_results": 5,
            "min_confidence": 0.3,
            "chunk_size": 512,
            "system_prompt": "default",
        },
    }

    for key, default in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default


def get_pipeline() -> RAGPipeline | None:
    """
    Get or create the RAG pipeline.

    Lazily initializes all components on first call.

    Returns:
        Initialized RAGPipeline, or None if initialization fails.
    """
    if st.session_state.pipeline is not None:
        return st.session_state.pipeline

    try:
        config = get_model_config()
        backend = config.get("backend", "ollama")

        # Create LLM client
        if backend == "ollama":
            llm = create_client("ollama", host=config["ollama"]["host"])
            model_name = config["ollama"]["default_model"]
        else:
            llm = create_client(
                "llama_cpp",
                n_ctx=config["llama_cpp"]["n_ctx"],
                n_gpu_layers=config["llama_cpp"]["n_gpu_layers"],
            )
            model_name = config["llama_cpp"]["default_model"]

        llm.load_model(model_name)
        st.session_state.llm_client = llm

        # Create embedding client
        emb_config = config.get("embedding", {})
        embedding = LocalEmbeddingClient(
            model_name=emb_config.get("default_model", "all-MiniLM-L6-v2"),
            cache_dir=emb_config.get("model_cache_dir"),
        )
        embedding.load_model()
        st.session_state.embedding_client = embedding

        # Create vector store
        store = ChromaVectorStore()
        st.session_state.vectorstore = store

        # Create pipeline
        settings = st.session_state.settings
        pipeline = RAGPipeline(
            llm_client=llm,
            embedding_client=embedding,
            vectorstore=store,
            chunk_size=settings["chunk_size"],
            n_results=settings["n_results"],
        )
        st.session_state.pipeline = pipeline
        st.session_state.model_loaded = True

        # Create evaluator (disabled by default, enabled via sidebar toggle)
        evaluator = RAGEvaluator()
        st.session_state.evaluator = evaluator

        return pipeline

    except Exception as e:
        st.error(f"Failed to initialize pipeline: {e}")
        return None


def add_message(
    role: str,
    content: str,
    *,
    sources: list[dict] | None = None,
    validation_warnings: list[str] | None = None,
    validation_passed: bool | None = None,
) -> None:
    """
    Add a message to the conversation history.

    Args:
        role: "user" or "assistant".
        content: Message text.
        sources: Optional serializable citation dicts for assistant messages.
        validation_warnings: Optional Layer 4 warnings to surface in the UI.
        validation_passed: Optional Layer 4 pass/fail flag for assistant messages.
    """
    message: dict = {"role": role, "content": content}
    if sources is not None:
        message["sources"] = sources
    if validation_warnings:
        message["validation_warnings"] = list(validation_warnings)
    if validation_passed is not None:
        message["validation_passed"] = validation_passed
    st.session_state.messages.append(message)


def get_messages() -> list[dict]:
    """
    Get the conversation history.

    Returns:
        List of message dictionaries with role and content keys.
    """
    return st.session_state.messages


def clear_conversation() -> None:
    """
    Clear the conversation history.
    """
    st.session_state.messages = []


def get_settings() -> dict:
    """
    Get current settings.

    Returns:
        Dictionary of current settings.
    """
    return st.session_state.settings


def update_settings(**kwargs) -> None:
    """
    Update settings.

    Args:
        **kwargs: Setting key-value pairs to update.
    """
    st.session_state.settings.update(kwargs)


def switch_model(model_name: str) -> bool:
    """
    Switch the active LLM model at runtime.

    Loads the new model on the existing client and rebuilds the pipeline
    so subsequent queries use the new model.

    Args:
        model_name: Ollama model name (e.g., "mistral:latest").

    Returns:
        True if the switch succeeded, False otherwise.
    """
    llm = st.session_state.get("llm_client")
    if not llm:
        return False

    try:
        llm.load_model(model_name)
        st.session_state.llm_client = llm

        # Rebuild pipeline with new model
        embedding = st.session_state.get("embedding_client")
        store = st.session_state.get("vectorstore")
        if embedding and store:
            settings = st.session_state.settings
            st.session_state.pipeline = RAGPipeline(
                llm_client=llm,
                embedding_client=embedding,
                vectorstore=store,
                chunk_size=settings["chunk_size"],
                n_results=settings["n_results"],
            )

        st.session_state.model_loaded = True
        return True

    except Exception:
        return False
