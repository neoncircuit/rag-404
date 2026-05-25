"""
Reusable Streamlit UI components for the RAG application.
"""

import psutil
import streamlit as st

from src.app.state import clear_conversation, get_settings, switch_model, update_settings
from src.rag.pipeline import RAGPipeline
from src.utils.resource_monitor import get_gpu_memory, get_system_memory


def render_sidebar() -> None:
    """
    Render the sidebar with settings and controls.
    """
    with st.sidebar:
        st.title("RAG-404")
        st.caption("Privacy-first offline RAG")

        st.divider()

        # System status
        render_system_status()

        st.divider()

        # Settings
        render_settings_panel()

        st.divider()

        # Collection manager
        render_collection_manager()

        st.divider()

        # Actions
        if st.button("Clear Conversation", use_container_width=True):
            clear_conversation()
            st.rerun()


def render_system_status() -> None:
    """
    Render system status indicators including model selector.
    """
    st.subheader("System Status")

    mem = get_system_memory()
    cpu_percent = psutil.cpu_percent(interval=None)
    gpu = get_gpu_memory()

    ram_available = mem["available_gb"]
    ram_total = mem["total_gb"]

    col1, col2 = st.columns(2)
    with col1:
        st.metric("RAM", f"{ram_available} / {ram_total} GB")
    with col2:
        if gpu:
            vram_free = round(gpu["free_mb"] / 1024, 1)
            vram_total = round(gpu["total_mb"] / 1024, 1)
            st.metric("VRAM", f"{vram_free} / {vram_total} GB")
        else:
            st.metric("CPU", f"{cpu_percent}%")

    # Model selector
    render_model_selector()

    # Document count
    store = st.session_state.get("vectorstore")
    if store:
        stats = store.get_collection_stats()
        st.info(f"Chunks indexed: {stats['document_count']}")


def render_model_selector() -> None:
    """
    Render a dropdown to select the active LLM model from available Ollama models.
    """
    llm = st.session_state.get("llm_client")
    if not llm:
        st.warning("Model not loaded")
        return

    try:
        models = llm.list_models()
    except Exception:
        st.warning("Cannot connect to Ollama")
        return

    if not models:
        st.warning("No models available")
        return

    model_names = [m["name"] for m in models]
    model_labels = [f"{m['name']} ({m['size_gb']} GB)" for m in models]

    current_model = llm.model_name
    # Match current model to list (handle "mistral" vs "mistral:latest")
    current_index = 0
    for i, name in enumerate(model_names):
        if current_model in name or name in current_model:
            current_index = i
            break

    selected_label = st.selectbox(
        "Model",
        options=model_labels,
        index=current_index,
    )
    selected_name = model_names[model_labels.index(selected_label)]

    if selected_name != model_names[current_index]:
        with st.spinner(f"Loading {selected_name}..."):
            if switch_model(selected_name):
                st.rerun()
            else:
                st.error(f"Failed to load {selected_name}")
    else:
        st.success(f"Model: {current_model}")


def render_settings_panel() -> None:
    """
    Render the generation settings panel and evaluation controls.
    """
    st.subheader("Settings")
    settings = get_settings()

    temperature = st.slider(
        "Temperature",
        min_value=0.0,
        max_value=1.5,
        value=settings["temperature"],
        step=0.1,
        help="Lower = more focused, Higher = more creative",
    )
    max_tokens = st.slider(
        "Max Tokens",
        min_value=64,
        max_value=2048,
        value=settings["max_tokens"],
        step=64,
    )
    n_results = st.slider(
        "Retrieved Chunks",
        min_value=1,
        max_value=20,
        value=settings["n_results"],
        help="Number of document chunks to retrieve per query",
    )
    min_confidence = st.slider(
        "Min Confidence",
        min_value=0.0,
        max_value=1.0,
        value=settings["min_confidence"],
        step=0.05,
        help="Minimum retrieval score. Below this, the system says 'I don't know' instead of guessing",
    )

    system_prompt = st.selectbox(
        "Domain",
        options=["default", "legal", "medical"],
        index=["default", "legal", "medical"].index(settings["system_prompt"]),
    )

    update_settings(
        temperature=temperature,
        max_tokens=max_tokens,
        n_results=n_results,
        min_confidence=min_confidence,
        system_prompt=system_prompt,
    )

    st.divider()

    # Evaluation controls
    render_evaluation_panel()


def render_evaluation_panel() -> None:
    """
    Render evaluation controls in the sidebar.

    Provides a toggle to enable/disable evaluation, judge backend
    selection, and scoring criteria checkboxes. Settings are stored
    in session state and used to configure the RAGEvaluator.
    """
    st.subheader("Evaluation")

    eval_settings = st.session_state.settings.get("evaluation", {})
    enabled = eval_settings.get("enabled", False)

    enabled = st.toggle(
        "Enable Evaluation",
        value=enabled,
        help="Run LLM-as-a-judge scoring on each query",
    )

    if enabled:
        backend = st.selectbox(
            "Judge Backend",
            options=["ollama", "gemini", "anthropic"],
            index=["ollama", "gemini", "anthropic"].index(
                eval_settings.get("backend", "ollama")
            ),
            help="LLM backend used for scoring responses",
        )

        criteria = st.multiselect(
            "Scoring Criteria",
            options=["faithfulness", "relevance", "completeness"],
            default=eval_settings.get(
                "criteria", ["faithfulness", "relevance", "completeness"]
            ),
            help="Which quality dimensions to score",
        )

        eval_settings = {
            "enabled": True,
            "backend": backend,
            "criteria": criteria,
        }

        # Show judge health status
        evaluator = st.session_state.get("evaluator")
        if evaluator and evaluator.judge:
            if evaluator.judge.health_check():
                st.success(f"Judge: {evaluator.judge.model_name}")
            else:
                st.warning(f"Judge unavailable: {evaluator.judge.model_name}")
    else:
        eval_settings = {"enabled": False}

    update_settings(evaluation=eval_settings)


def render_document_upload(pipeline: RAGPipeline | None) -> None:
    """
    Render the document upload widget.

    Args:
        pipeline: The RAGPipeline instance.
    """
    st.subheader("Upload Documents")

    uploaded_files = st.file_uploader(
        "Choose files to index",
        type=["pdf", "txt", "md", "docx"],
        accept_multiple_files=True,
    )

    col1, col2 = st.columns(2)

    with col1:
        if uploaded_files and st.button("Ingest Documents", type="primary", use_container_width=True):
            import os
            import tempfile
            from pathlib import Path

            with st.spinner("Processing documents..."):
                total_chunks = 0
                for uploaded_file in uploaded_files:
                    tmp_path = None
                    try:
                        with tempfile.NamedTemporaryFile(
                            delete=False, suffix=Path(uploaded_file.name).suffix
                        ) as tmp:
                            tmp.write(uploaded_file.getvalue())
                            tmp_path = tmp.name
                        result = pipeline.ingest(tmp_path, original_name=uploaded_file.name)
                        total_chunks += result.chunks_created
                        st.write(
                            f"  {uploaded_file.name}: "
                            f"{result.chunks_created} chunks ({result.time_elapsed:.1f}s)"
                        )
                    finally:
                        if tmp_path:
                            os.unlink(tmp_path)

                st.success(f"Indexed {total_chunks} chunks from {len(uploaded_files)} files")

    with col2:
        store = st.session_state.get("vectorstore")
        documents = store.list_documents() if store else []
        if documents:
            doc_options = {doc["filename"]: doc["document_id"] for doc in documents}
            selected_doc = st.selectbox(
                "Document to summarize",
                options=list(doc_options.keys()),
                label_visibility="collapsed",
            )
            if pipeline and st.button("Summarize Document", use_container_width=True):
                st.session_state["run_summarization"] = True
                st.session_state["summarize_document_id"] = doc_options[selected_doc]
                st.session_state["summarize_document_name"] = selected_doc
        else:
            st.button("Summarize Document", use_container_width=True, disabled=True)


def render_chat_message(role: str, content: str) -> None:
    """
    Render a single chat message.

    Args:
        role: "user" or "assistant".
        content: Message text.
    """
    with st.chat_message(role):
        st.markdown(content)


def render_collection_manager() -> None:
    """
    Render the collection management panel.
    """
    st.subheader("Collections")

    store = st.session_state.get("vectorstore")
    if not store:
        st.warning("Vector store not initialized")
        return

    collections = store.list_collections()
    stats = store.get_collection_stats()
    current = stats["collection_name"]

    # Select collection
    selected = st.selectbox(
        "Active Collection",
        options=collections,
        index=collections.index(current) if current in collections else 0,
    )
    if selected != current:
        store.switch_collection(selected)
        st.rerun()

    # Indexed documents
    documents = store.list_documents()
    if documents:
        st.caption(f"{len(documents)} document(s), {stats['document_count']} chunks")
        for doc in documents:
            col1, col2 = st.columns([3, 1])
            with col1:
                label = doc["filename"]
                # Truncate long tmp paths to just the hash
                if "/tmp/" in label:
                    label = f"[unnamed] ({doc['file_type']})"
                st.text(f"{label} ({doc['chunk_count']})")
            with col2:
                if st.button("X", key=f"del_{doc['document_id']}", help="Remove document"):
                    store.delete_by_document_id(doc["document_id"])
                    st.rerun()
        if st.button("Clear All", use_container_width=True):
            for doc in documents:
                store.delete_by_document_id(doc["document_id"])
            st.rerun()
    else:
        st.caption("No documents indexed")

    st.divider()

    # Create new collection
    new_name = st.text_input("New collection name")
    if new_name and st.button("Create"):
        store.create_collection(new_name)
        store.switch_collection(new_name)
        st.rerun()
