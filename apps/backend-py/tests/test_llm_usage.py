"""Tests for the token counts that both backends report."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from src.llm.llama_cpp_client import LlamaCppClient
from src.llm.ollama_client import OllamaClient
from src.llm.usage import ModelCall, add_up

PROMPT = "Who was the plaintiff in this case? " * 10  # 360 bytes


def ollama_reply(text: str = "", read: int | None = None, written: int | None = None) -> dict:
    """Part of a reply. Only the last one has counts."""
    return {"response": text, "prompt_eval_count": read, "eval_count": written, "eval_duration": 2_000_000_000}


@pytest.fixture
def ollama() -> tuple[OllamaClient, MagicMock]:
    """Client with a fake server that runs the model with 4096 tokens."""
    with patch("src.llm.ollama_client.ollama.Client") as factory:
        client = OllamaClient()
    server = factory.return_value
    server.list.return_value = SimpleNamespace(models=[SimpleNamespace(model="m:7b", size=10**10, modified_at=None)])
    server.ps.return_value = SimpleNamespace(
        models=[
            SimpleNamespace(model="other:1b", context_length=99),
            SimpleNamespace(model="m:7b", context_length=4096),
        ]
    )
    client.load_model("m:7b")
    return client, server


class TestAddUp:
    def test_no_call_has_no_usage(self) -> None:
        assert add_up((), 4096) is None

    def test_calls_are_added_and_the_fullest_counts(self) -> None:
        usage = add_up((ModelCall(100, 20, 1.0), ModelCall(1000, 200, 4.0), ModelCall(50, 5, None)), 4096)
        assert usage is not None
        assert (usage.calls, usage.read_tokens, usage.written_tokens) == (3, 1150, 225)
        assert usage.context_used == 1200
        assert usage.context_size == 4096
        assert usage.tokens_per_second == 44.0  # 220 tokens in the 5 seconds that were measured
        assert usage.context_cut is False

    def test_a_cut_prompt_means_a_full_context(self) -> None:
        usage = add_up((ModelCall(2050, 20, 1.0, cut=True),), 4096)
        assert usage is not None
        assert (usage.context_used, usage.context_cut) == (4096, True)

    def test_writing_past_the_end_means_cut(self) -> None:
        """Ollama goes on writing and forgets the start."""
        usage = add_up((ModelCall(3996, 400, 1.0),), 4096)
        assert usage is not None
        assert (usage.context_used, usage.context_cut) == (4096, True)

    def test_unknown_size_and_speed_stay_unknown(self) -> None:
        usage = add_up((ModelCall(10, 0, 0.0),), None)
        assert usage is not None
        assert (usage.context_size, usage.tokens_per_second, usage.context_used) == (None, None, 10)


class TestOllama:
    def test_streamed_and_whole_answers_report_the_same(self, ollama: tuple[OllamaClient, MagicMock]) -> None:
        client, server = ollama
        server.generate.return_value = ollama_reply("Pang", 90, 40)
        client.start_usage()
        assert client.generate(PROMPT) == "Pang"
        whole = client.usage()

        server.generate.return_value = iter([ollama_reply("Pa"), ollama_reply("ng"), ollama_reply("", 90, 40)])
        client.start_usage()
        assert "".join(client.generate_stream(PROMPT)) == "Pang"
        assert client.usage() == whole
        assert whole is not None
        assert (whole.read_tokens, whole.written_tokens, whole.tokens_per_second) == (90, 40, 20.0)
        assert (whole.context_size, whole.context_cut) == (4096, False)

    def test_start_forgets_earlier_answers(self, ollama: tuple[OllamaClient, MagicMock]) -> None:
        client, server = ollama
        server.generate.return_value = ollama_reply("x", 90, 40)
        client.generate(PROMPT)
        client.start_usage()
        assert client.usage() is None

    def test_shortened_prompt_is_noticed(self, ollama: tuple[OllamaClient, MagicMock]) -> None:
        """Ollama gives no error and counts only what is left."""
        client, server = ollama
        server.generate.return_value = ollama_reply("x", 2050, 5)
        client.start_usage()
        client.generate("word " * 6000)
        usage = client.usage()
        assert usage is not None and usage.context_cut

    def test_missing_counts_are_not_shown_as_zero(self, ollama: tuple[OllamaClient, MagicMock]) -> None:
        client, server = ollama
        server.generate.return_value = {"response": "x"}
        client.start_usage()
        client.generate(PROMPT)
        assert client.usage() is None

    @pytest.mark.parametrize("problem", [ConnectionError("gone"), None])
    def test_unknown_context_does_not_break_the_answer(
        self, ollama: tuple[OllamaClient, MagicMock], problem: Exception | None
    ) -> None:
        client, server = ollama
        server.generate.return_value = ollama_reply("x", 90, 40)
        server.ps.side_effect = problem
        server.ps.return_value = SimpleNamespace(models=[SimpleNamespace(model="m:7b")])
        client.start_usage()
        client.generate(PROMPT)
        usage = client.usage()
        assert usage is not None
        assert usage.context_size is None

    def test_estimate_knows_digits_and_other_scripts(self, ollama: tuple[OllamaClient, MagicMock]) -> None:
        """Real counts of qwen2.5: a digit is a token, and the Chinese sentence has 16."""
        client, _ = ollama
        assert client.count_tokens("word " * 40) == 50
        assert client.count_tokens("1994") == 4
        assert 14 <= client.count_tokens("原告是死者的母亲，她因女儿的死亡而患上严重抑郁症。") <= 25


class TestLlamaCpp:
    @pytest.fixture
    def client(self) -> LlamaCppClient:
        """Client whose model has one token for each word."""
        client = LlamaCppClient(n_ctx=2048)
        client._model = MagicMock()
        client._model.tokenize.side_effect = lambda text, **_: text.split()
        return client

    def test_whole_answer(self, client: LlamaCppClient) -> None:
        client._model.return_value = {
            "choices": [{"text": "It was Pang"}],
            "usage": {"prompt_tokens": 70, "completion_tokens": 3},
        }
        client.start_usage()
        assert client.generate(PROMPT) == "It was Pang"
        usage = client.usage()
        assert usage is not None
        assert (usage.read_tokens, usage.written_tokens, usage.context_size) == (70, 3, 2048)

    def test_streamed_answer_is_counted_with_the_tokenizer(self, client: LlamaCppClient) -> None:
        client._model.return_value = iter([{"choices": [{"text": part}]} for part in ("It ", "was ", "Pang", "")])
        client.start_usage()
        assert "".join(client.generate_stream(PROMPT)) == "It was Pang"
        usage = client.usage()
        assert usage is not None
        assert (usage.read_tokens, usage.written_tokens) == (70, 3)
        assert usage.tokens_per_second is not None and usage.tokens_per_second > 0
