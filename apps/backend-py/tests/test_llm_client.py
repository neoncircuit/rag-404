"""
Tests for Module 2: LLM clients (mock-based, no model download needed).
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.handlers.error_handler import GGUFValidationError, ModelLoadError
from src.llm.base import LocalLLMBase
from src.llm.utils import create_client, list_available_models, validate_gguf


class TestLocalLLMBase:
    """
    Test that the abstract interface is properly defined.
    """

    def test_cannot_instantiate(self):
        with pytest.raises(TypeError):
            LocalLLMBase()

    def test_interface_methods(self):
        methods = [
            "load_model",
            "generate",
            "generate_stream",
            "count_tokens",
            "unload_model",
        ]
        for method in methods:
            assert hasattr(LocalLLMBase, method)

    def test_interface_properties(self):
        props = ["context_size", "model_loaded", "model_name"]
        for prop in props:
            assert hasattr(LocalLLMBase, prop)


class TestOllamaClient:
    @patch("src.llm.ollama_client.ollama.Client")
    def test_cloud_models_are_neither_listed_nor_loaded(self, mock_client_cls):
        """They would send document text to an outside server."""
        from src.llm.ollama_client import OllamaClient

        server = mock_client_cls.return_value
        sizes = {"qwen2.5:7b": 4_400_000_000, "gpt-oss:120b-cloud": 384, "glm-4.6:cloud": 384, "my-copy:latest": 384}
        models = [MagicMock(model=name, size=size, modified_at=None) for name, size in sizes.items()]
        server.list.return_value = MagicMock(models=models)

        client = OllamaClient()
        assert [entry["name"] for entry in client.list_models()] == ["qwen2.5:7b"]
        for name in ("gpt-oss:120b-cloud", "glm-4.6:cloud"):
            with pytest.raises(ModelLoadError):
                client.load_model(name)
        server.pull.assert_not_called()

    @pytest.mark.parametrize(
        ("capabilities", "expected"), [(["completion", "tools"], True), (["embedding"], False), (None, True)]
    )
    @patch("src.llm.ollama_client.ollama.Client")
    def test_embedding_models_cannot_generate(self, mock_client_cls, capabilities, expected):
        """Older Ollama versions do not say what a model can do."""
        from src.llm.ollama_client import OllamaClient

        mock_client_cls.return_value.show.return_value = MagicMock(capabilities=capabilities)
        assert OllamaClient().can_generate("m") is expected

    @patch("src.llm.ollama_client.ollama.Client")
    def test_keep_loaded_writes_nothing_and_sets_the_time(self, mock_client_cls):
        """Other options would make Ollama load the model again for the next question."""
        from src.llm.ollama_client import OllamaClient

        server = mock_client_cls.return_value
        server.list.return_value = MagicMock(models=[MagicMock(model="qwen2.5:7b", size=4_700_000_000)])
        client = OllamaClient()
        with pytest.raises(ModelLoadError):
            client.keep_loaded(180)
        client.load_model("qwen2.5:7b")
        client.keep_loaded(180)
        server.generate.assert_called_once_with(model="qwen2.5:7b", prompt="", keep_alive="180m")

    @patch("src.llm.ollama_client.ollama.Client")
    def test_load_model(self, mock_client_cls):
        from src.llm.ollama_client import OllamaClient

        mock_instance = MagicMock()
        mock_model = MagicMock()
        mock_model.model = "mistral:latest"
        mock_model.size = 4_400_000_000
        mock_model.modified_at = None
        mock_instance.list.return_value = MagicMock(models=[mock_model])
        mock_client_cls.return_value = mock_instance

        client = OllamaClient()
        client.load_model("mistral")

        assert client.model_loaded
        assert client.model_name == "mistral"

    @patch("src.llm.ollama_client.ollama.Client")
    def test_generate(self, mock_client_cls):
        from src.llm.ollama_client import OllamaClient

        mock_instance = MagicMock()
        mock_model = MagicMock()
        mock_model.model = "mistral:latest"
        mock_model.size = 4_400_000_000
        mock_model.modified_at = None
        mock_instance.list.return_value = MagicMock(models=[mock_model])
        mock_instance.generate.return_value = {"response": "Test response"}
        mock_client_cls.return_value = mock_instance

        client = OllamaClient()
        client.load_model("mistral")
        result = client.generate("Hello")

        assert result == "Test response"

    @patch("src.llm.ollama_client.ollama.Client")
    def test_generate_without_model_raises(self, mock_client_cls):
        from src.llm.ollama_client import OllamaClient

        mock_client_cls.return_value = MagicMock()
        client = OllamaClient()

        with pytest.raises(ModelLoadError):
            client.generate("Hello")

    @patch("src.llm.ollama_client.ollama.Client")
    def test_count_tokens(self, mock_client_cls):
        from src.llm.ollama_client import OllamaClient

        mock_instance = MagicMock()
        mock_model = MagicMock()
        mock_model.model = "mistral:latest"
        mock_model.size = 4_400_000_000
        mock_model.modified_at = None
        mock_instance.list.return_value = MagicMock(models=[mock_model])
        mock_client_cls.return_value = mock_instance

        client = OllamaClient()
        client.load_model("mistral")

        count = client.count_tokens("Hello world, this is a test")
        assert count > 0

    @patch("src.llm.ollama_client.ollama.Client")
    def test_unload_model(self, mock_client_cls):
        from src.llm.ollama_client import OllamaClient

        mock_instance = MagicMock()
        mock_model = MagicMock()
        mock_model.model = "mistral:latest"
        mock_model.size = 4_400_000_000
        mock_model.modified_at = None
        mock_instance.list.return_value = MagicMock(models=[mock_model])
        mock_client_cls.return_value = mock_instance

        client = OllamaClient()
        client.load_model("mistral")
        assert client.model_loaded

        client.unload_model()
        assert not client.model_loaded


class TestLlamaCppClient:
    def test_load_nonexistent_model(self):
        from src.llm.llama_cpp_client import LlamaCppClient

        client = LlamaCppClient()
        with pytest.raises(ModelLoadError, match="File not found"):
            client.load_model("/nonexistent/model.gguf")

    def test_load_non_gguf_extension(self, tmp_path):
        from src.llm.llama_cpp_client import LlamaCppClient

        fake = tmp_path / "model.bin"
        fake.write_bytes(b"fake data")

        client = LlamaCppClient()
        with pytest.raises(GGUFValidationError, match="File must have .gguf extension"):
            client.load_model(str(fake))

    def test_generate_without_model(self):
        from src.llm.llama_cpp_client import LlamaCppClient

        client = LlamaCppClient()
        with pytest.raises(ModelLoadError):
            client.generate("Hello")

    def test_properties_default(self):
        from src.llm.llama_cpp_client import LlamaCppClient

        client = LlamaCppClient(n_ctx=2048)
        assert not client.model_loaded
        assert client.model_name == ""
        assert client.context_size == 2048


class TestCreateClient:
    def test_create_ollama(self):
        with patch("src.llm.ollama_client.OllamaClient") as mock:
            create_client("ollama")
            mock.assert_called_once()

    def test_create_llama_cpp(self):
        with patch("src.llm.llama_cpp_client.LlamaCppClient") as mock:
            create_client("llama_cpp", n_ctx=2048)
            mock.assert_called_once()

    def test_unknown_backend(self):
        with pytest.raises(ValueError, match="Unknown backend"):
            create_client("unknown")


class TestGGUFValidation:
    def test_valid_gguf(self, tmp_path):
        gguf = tmp_path / "model.gguf"
        gguf.write_bytes(b"GGUF" + b"\x00" * 100)
        assert validate_gguf(str(gguf)) is True

    def test_invalid_magic(self, tmp_path):
        gguf = tmp_path / "model.gguf"
        gguf.write_bytes(b"FAKE" + b"\x00" * 100)
        assert validate_gguf(str(gguf)) is False

    def test_nonexistent_file(self):
        assert validate_gguf("/nonexistent/file.gguf") is False

    def test_too_small_file(self, tmp_path):
        gguf = tmp_path / "tiny.gguf"
        gguf.write_bytes(b"GG")
        assert validate_gguf(str(gguf)) is False


class TestListModels:
    def test_list_from_empty_dir(self, tmp_path):
        models = list_available_models(str(tmp_path))
        assert models == []

    def test_list_with_gguf(self, tmp_path):
        gguf = tmp_path / "test-model.gguf"
        gguf.write_bytes(b"GGUF" + b"\x00" * 100)

        models = list_available_models(str(tmp_path))
        assert len(models) == 1
        assert models[0]["name"] == "test-model"
        assert models[0]["valid"] is True

    def test_list_nonexistent_dir(self):
        models = list_available_models("/nonexistent/dir")
        assert models == []
