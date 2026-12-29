"""
Tests for the query rewriting module.
"""

from unittest.mock import MagicMock

import pytest

from src.rag.query_rewriter import QueryRewriter


@pytest.fixture
def mock_llm() -> MagicMock:
    """
    Mock LLM client for query rewriting tests.
    """
    client = MagicMock(context_size=4096)
    client.count_tokens.side_effect = lambda text: len(text) // 4
    client.generate.return_value = "How do I install KubeCraft on ARM-based nodes?"
    return client


@pytest.fixture
def rewriter(mock_llm: MagicMock) -> QueryRewriter:
    """
    QueryRewriter with default config and mock LLM.
    """
    return QueryRewriter(
        llm=mock_llm,
        config={
            "enabled": True,
            "max_history_turns": 4,
            "max_rewrite_tokens": 128,
            "rewrite_temperature": 0.0,
        },
        prompt_config={
            "query_rewrite": "History:\n{history}\nFollow-up: {question}\nStandalone:",
        },
    )


class TestQueryRewriter:
    """
    Tests for QueryRewriter.rewrite() early returns and rewrite logic.
    """

    def test_no_history_returns_original(self, rewriter: QueryRewriter) -> None:
        """Empty history — no rewrite, original question returned."""
        result = rewriter.rewrite("What is RAG?", [])
        assert result == "What is RAG?"

    def test_single_message_returns_original(self, rewriter: QueryRewriter) -> None:
        """Only one message in history — not enough context for rewriting."""
        result = rewriter.rewrite("What is RAG?", [{"role": "user", "content": "Hi"}])
        assert result == "What is RAG?"

    def test_no_assistant_turn_returns_original(self, rewriter: QueryRewriter) -> None:
        """History has messages but no assistant turn — first query."""
        history = [
            {"role": "user", "content": "What is RAG?"},
            {"role": "user", "content": "Tell me more"},
        ]
        result = rewriter.rewrite("And on ARM?", history)
        assert result == "And on ARM?"

    def test_followup_gets_rewritten(self, rewriter: QueryRewriter, mock_llm: MagicMock) -> None:
        """Follow-up with prior exchange triggers rewrite via LLM."""
        history = [
            {"role": "user", "content": "How do I install KubeCraft?"},
            {"role": "assistant", "content": "You can install KubeCraft with helm..."},
        ]
        result = rewriter.rewrite("And on ARM?", history)
        assert result == "How do I install KubeCraft on ARM-based nodes?"
        mock_llm.generate.assert_called_once()

    def test_history_truncation(self, mock_llm: MagicMock) -> None:
        """Long history is truncated to max_history_turns pairs."""
        mock_llm.generate.return_value = "rewritten query"
        rewriter = QueryRewriter(
            llm=mock_llm,
            config={
                "enabled": True,
                "max_history_turns": 2,
                "max_rewrite_tokens": 64,
                "rewrite_temperature": 0.0,
            },
            prompt_config={"query_rewrite": "{history}\n{question}"},
        )
        # 5 exchanges = 10 messages, should only use last 4 (2 turns)
        history = []
        for i in range(5):
            history.append({"role": "user", "content": f"Q{i}"})
            history.append({"role": "assistant", "content": f"A{i}"})

        rewriter.rewrite("follow-up", history)

        call_args = mock_llm.generate.call_args[0][0]
        # Should contain Q3, A3, Q4, A4 (last 2 turns) but NOT Q0
        assert "Q3" in call_args
        assert "A4" in call_args
        assert "Q0" not in call_args

    def test_llm_failure_fallback(self, rewriter: QueryRewriter, mock_llm: MagicMock) -> None:
        """LLM raises exception — falls back to original question."""
        mock_llm.generate.side_effect = RuntimeError("OOM")
        history = [
            {"role": "user", "content": "What is KubeCraft?"},
            {"role": "assistant", "content": "KubeCraft is..."},
        ]
        result = rewriter.rewrite("And on ARM?", history)
        assert result == "And on ARM?"

    def test_disabled_config(self, mock_llm: MagicMock) -> None:
        """Feature disabled — no rewrite attempted."""
        rewriter = QueryRewriter(
            llm=mock_llm,
            config={"enabled": False},
            prompt_config={},
        )
        history = [
            {"role": "user", "content": "What is KubeCraft?"},
            {"role": "assistant", "content": "KubeCraft is..."},
        ]
        result = rewriter.rewrite("And on ARM?", history)
        assert result == "And on ARM?"
        mock_llm.generate.assert_not_called()

    def test_empty_llm_response_fallback(self, rewriter: QueryRewriter, mock_llm: MagicMock) -> None:
        """LLM returns empty string — falls back to original question."""
        mock_llm.generate.return_value = "   "
        history = [
            {"role": "user", "content": "What is KubeCraft?"},
            {"role": "assistant", "content": "KubeCraft is..."},
        ]
        result = rewriter.rewrite("And on ARM?", history)
        assert result == "And on ARM?"
