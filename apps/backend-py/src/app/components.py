"""
Reusable Streamlit UI components for the RAG application.
"""

import psutil
import streamlit as st

from src.app.state import clear_conversation, get_settings, switch_model, update_settings
from src.rag.ingestion import DocumentLoader
from src.rag.pipeline import RAGPipeline
from src.utils.resource_monitor import get_gpu_memory, get_system_memory


def _extract_file_preview(uploaded_file) -> dict | None:
    """
    Extract a text preview for an uploaded file without indexing it.

    Results are cached in Streamlit session state keyed by file name and size
    to avoid re-extracting on every interaction.

    Args:
        uploaded_file: A Streamlit UploadedFile object.

    Returns:
        Dict with keys: text, chars, total_pages, file_type, quality (PDF only),
        or None if extraction fails. On failure the dict contains an "error" key.
    """
    import os
    import tempfile
    from pathlib import Path

    cache_namespace = st.session_state.setdefault("file_preview_cache", {})
    cache_key = f"{uploaded_file.name}:{getattr(uploaded_file, 'size', 0)}"
    if cache_key in cache_namespace:
        return cache_namespace[cache_key]

    suffix = Path(uploaded_file.name).suffix
    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(uploaded_file.getvalue())
            tmp_path = tmp.name
        docs = DocumentLoader().load(tmp_path)
    except Exception as exc:  # noqa: BLE001 - preview is best-effort
        result = {"error": str(exc)}
        cache_namespace[cache_key] = result
        return result
    finally:
        if tmp_path:
            os.unlink(tmp_path)

    text = "\n\n".join(doc.content for doc in docs)
    total_pages = max(
        (doc.metadata.get("total_pages", 0) for doc in docs),
        default=0,
    )
    quality = None
    if suffix.lower() == ".pdf":
        quality = DocumentLoader.assess_pdf_quality(docs, total_pages)

    result = {
        "text": text,
        "chars": len(text),
        "total_pages": total_pages,
        "file_type": suffix.lstrip(".").lower(),
        "quality": quality,
    }
    cache_namespace[cache_key] = result
    return result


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
            index=["ollama", "gemini", "anthropic"].index(eval_settings.get("backend", "ollama")),
            help="LLM backend used for scoring responses",
        )

        criteria = st.multiselect(
            "Scoring Criteria",
            options=["faithfulness", "relevance", "completeness"],
            default=eval_settings.get("criteria", ["faithfulness", "relevance", "completeness"]),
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
                        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_file.name).suffix) as tmp:
                            tmp.write(uploaded_file.getvalue())
                            tmp_path = tmp.name
                        result = pipeline.ingest(tmp_path, original_name=uploaded_file.name)
                        total_chunks += result.chunks_created
                        st.write(f"  {uploaded_file.name}: {result.chunks_created} chunks ({result.time_elapsed:.1f}s)")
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

    if uploaded_files:
        with st.expander("Preview extraction", expanded=False):
            for uploaded_file in uploaded_files:
                st.caption(uploaded_file.name)
                preview = _extract_file_preview(uploaded_file)
                if preview is None or preview.get("error"):
                    error_msg = (
                        preview.get("error", "Could not extract text.") if preview else "Could not extract text."
                    )
                    st.error(error_msg)
                    continue

                metric_cols = st.columns([1, 1, 2])
                with metric_cols[0]:
                    st.metric("Characters", preview["chars"])
                with metric_cols[1]:
                    if preview.get("total_pages"):
                        st.metric("Pages", preview["total_pages"])
                with metric_cols[2]:
                    quality = preview.get("quality")
                    if quality:
                        if quality["status"] == "critical":
                            st.error(quality["message"])
                            st.caption("Optional local OCR: see docs/setup_guide.md (Optional OCR for scanned PDFs).")
                        elif quality["status"] == "warning":
                            st.warning(quality["message"])
                            st.caption(
                                "If answers look empty, consider OCR: docs/setup_guide.md "
                                "(Optional OCR for scanned PDFs)."
                            )
                        else:
                            st.success(quality["message"])

                st.text_area(
                    "Extracted text preview",
                    value=preview["text"][:2000],
                    height=150,
                    key=f"preview_text_{uploaded_file.name}_{preview['chars']}",
                    disabled=True,
                )


def serialize_stream_sources(sources: list) -> list[dict]:
    """
    Convert retrieval results into JSON-serializable citation dicts for session state.

    Args:
        sources: List of ``RetrievalResult`` objects from the pipeline.

    Returns:
        List of dicts with source path, page, score, snippet, and optional OCR backend.
    """
    from pathlib import Path

    serialized: list[dict] = []
    for result in sources:
        metadata = getattr(result.chunk, "metadata", None) or {}
        raw_source = str(metadata.get("source", "Unknown"))
        try:
            display_source = Path(raw_source).name
        except Exception:  # noqa: BLE001 - display fallback only
            display_source = raw_source
        content = getattr(result.chunk, "content", "") or ""
        entry: dict = {
            "source": display_source,
            "source_path": raw_source,
            "page": metadata.get("page"),
            "score": float(getattr(result, "score", 0.0) or 0.0),
            "snippet": content[:500],
        }
        if metadata.get("ocr_backend"):
            entry["ocr_backend"] = metadata["ocr_backend"]
        serialized.append(entry)
    return serialized


def render_sources_panel(sources: list[dict]) -> None:
    """
    Render expandable citation cards for retrieved chunks.

    Args:
        sources: Serializable citation dicts from ``serialize_stream_sources``.
    """
    if not sources:
        return

    with st.expander(f"Sources ({len(sources)})", expanded=False):
        for index, source in enumerate(sources, start=1):
            page = source.get("page")
            page_label = f", p. {page}" if page is not None else ""
            score = source.get("score", 0.0)
            ocr = source.get("ocr_backend")
            ocr_label = f" · OCR: {ocr}" if ocr else ""
            st.markdown(f"**[{index}]** `{source.get('source', 'Unknown')}`{page_label} — score {score:.3f}{ocr_label}")
            snippet = (source.get("snippet") or "").strip()
            if snippet:
                st.caption(snippet)


def render_domain_disclaimer(domain: str) -> None:
    """
    Show a persistent informational banner for professional domains.

    Args:
        domain: Active domain key (``default``, ``legal``, or ``medical``).
    """
    if domain == "medical":
        st.info(
            "Medical domain: answers are for informational purposes only and are not "
            "clinical or medical advice. Verify against primary sources and professional judgment."
        )
    elif domain == "legal":
        st.info(
            "Legal domain: answers are for research assistance only and are not legal advice. "
            "Verify citations against the source documents and qualified counsel."
        )


def render_chat_message(
    role: str,
    content: str,
    *,
    sources: list[dict] | None = None,
    validation_warnings: list[str] | None = None,
    validation_passed: bool | None = None,
) -> None:
    """
    Render a single chat message, optionally with citations and validation warnings.

    Args:
        role: "user" or "assistant".
        content: Message text.
        sources: Optional citation dicts for assistant replies.
        validation_warnings: Optional Layer 4 warnings.
        validation_passed: Optional Layer 4 pass/fail flag.
    """
    with st.chat_message(role):
        st.markdown(content)
        if role == "assistant":
            if validation_passed is False and validation_warnings:
                st.warning("Output validation flags: " + "; ".join(validation_warnings))
            elif validation_warnings:
                st.caption("Validation notes: " + "; ".join(validation_warnings))
            render_sources_panel(sources or [])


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
