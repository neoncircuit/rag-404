"""
RAG-404: Offline-First RAG Desktop Application.

Launch from apps/backend-py with: python -m streamlit run src/app/streamlit_app.py
"""

from collections.abc import Iterator

import streamlit as st

from src.app.components import (
    render_chat_message,
    render_document_upload,
    render_domain_disclaimer,
    render_sidebar,
    render_sources_panel,
    serialize_stream_sources,
)
from src.app.state import (
    add_message,
    get_messages,
    get_pipeline,
    get_settings,
    initialize_session,
)
from src.rag.answer_stream import AnswerStream


def stream_to_chat(generator: Iterator[str]) -> str:
    """
    Stream LLM output chunks into a Streamlit chat message.

    Renders tokens progressively with a cursor indicator, then finalises
    the rendered markdown when the stream ends.

    Args:
        generator: Yields text chunks from an LLM stream.

    Returns:
        The complete accumulated response string.
    """
    placeholder = st.empty()
    full_text = ""
    for chunk in generator:
        full_text += chunk
        placeholder.markdown(full_text + "▌")
    placeholder.markdown(full_text)
    return full_text


def show_progress(summary: AnswerStream) -> Iterator[str]:
    """
    Show how far a summary is, until its text starts.

    Args:
        summary: Summary that has not started.

    Yields:
        Text of the summary.
    """
    line = st.empty()
    shown = None
    for text in summary:
        if summary.progress and summary.progress != shown:
            shown = summary.progress
            work = "Reading section" if shown.stage == "read" else "Combining part"
            line.caption(f"{work} {shown.step} of {shown.steps}...")
        if text:
            line.empty()
            yield text


def validation_notice(passed: bool | None, warnings: list[str]) -> str | None:
    """
    Describe a Layer 4 result the user should know about.

    Args:
        passed: Layer 4 result, or None if the check did not run.
        warnings: Messages for the failed checks.

    Returns:
        Warning text, or None when the answer passed.
    """
    if passed is None:
        return "The final safety check did not run on this answer."
    if not passed:
        return "Output validation flags: " + ("; ".join(warnings) or "no details given")
    return None


def main() -> None:
    """
    Entry point for the RAG-404 Streamlit application.

    Configures the page, initialises session state, renders the sidebar,
    document upload section, and handles the chat input/response loop.
    """
    st.set_page_config(
        page_title="RAG-404",
        page_icon="🔒",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Initialize session state
    initialize_session()

    # Initialize pipeline before rendering sidebar so model status is accurate
    pipeline = get_pipeline()

    # Sidebar
    render_sidebar()

    # Main content
    st.title("RAG-404: Offline Document Q&A")
    st.caption("Ask questions about your documents. Everything runs locally -- no data leaves your machine.")

    settings = get_settings()
    render_domain_disclaimer(str(settings.get("system_prompt", "default")))

    if not pipeline:
        st.error(
            "Could not initialize the RAG pipeline. "
            "Check that Ollama is running (`ollama serve`) or that "
            "a GGUF model is configured in `config/model_config.yaml`."
        )
        st.stop()

    # Document upload section
    with st.expander("Upload Documents", expanded=False):
        render_document_upload(pipeline)

    st.divider()

    # Summarization triggered by "Summarize Document" button
    if st.session_state.pop("run_summarization", False):
        doc_id = st.session_state.pop("summarize_document_id", None)
        doc_name = st.session_state.pop("summarize_document_name", "the indexed document")
        add_message("user", f"Summarize: {doc_name}")
        render_chat_message("user", f"Summarize: {doc_name}")
        with st.chat_message("assistant"):
            summary = pipeline.summarize_document(document_id=doc_id)
            result = stream_to_chat(show_progress(summary))
            if notice := validation_notice(summary.validation_passed, summary.validation_warnings):
                st.warning(notice)
            elif summary.validation_warnings:
                st.info("; ".join(summary.validation_warnings))
        add_message(
            "assistant",
            result,
            validation_warnings=summary.validation_warnings,
            validation_passed=summary.validation_passed,
        )

    # Chat history
    for msg in get_messages():
        render_chat_message(
            msg["role"],
            msg["content"],
            sources=msg.get("sources"),
            validation_warnings=msg.get("validation_warnings"),
            validation_passed=msg.get("validation_passed"),
        )

    # Chat input
    if user_input := st.chat_input("Ask a question about your documents..."):
        settings = get_settings()
        add_message("user", user_input)
        render_chat_message("user", user_input)
        with st.chat_message("assistant"):
            answer_stream = pipeline.query_stream(
                user_input,
                history=st.session_state.messages,
                n_results=settings["n_results"],
                max_tokens=settings["max_tokens"],
                temperature=settings["temperature"],
                system_prompt=settings.get("system_prompt"),
                min_confidence=settings["min_confidence"],
            )
            result = stream_to_chat(answer_stream)
            sources = serialize_stream_sources(answer_stream.sources)
            validation_passed = answer_stream.validation_passed
            validation_warnings = answer_stream.validation_warnings
            if notice := validation_notice(validation_passed, validation_warnings):
                st.warning(notice)
            render_sources_panel(sources)
        add_message(
            "assistant",
            result,
            sources=sources,
            validation_warnings=validation_warnings,
            validation_passed=validation_passed,
        )


if __name__ == "__main__":
    main()
