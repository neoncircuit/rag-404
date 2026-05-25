"""
Tests for the caching system.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.cache import EmbeddingCache, ResponseCache


class TestEmbeddingCache:
    @pytest.fixture
    def cache(self, tmp_path):
        return EmbeddingCache(cache_dir=str(tmp_path))

    def test_set_and_get(self, cache):
        embedding = [0.1, 0.2, 0.3]
        cache.set("hello", "model-v1", embedding)

        result = cache.get("hello", "model-v1")
        assert result == embedding

    def test_get_missing(self, cache):
        result = cache.get("nonexistent", "model-v1")
        assert result is None

    def test_different_models(self, cache):
        cache.set("hello", "model-v1", [0.1, 0.2])
        cache.set("hello", "model-v2", [0.3, 0.4])

        assert cache.get("hello", "model-v1") == [0.1, 0.2]
        assert cache.get("hello", "model-v2") == [0.3, 0.4]

    def test_overwrite(self, cache):
        cache.set("hello", "model-v1", [0.1])
        cache.set("hello", "model-v1", [0.9])

        assert cache.get("hello", "model-v1") == [0.9]

    def test_clear(self, cache):
        cache.set("hello", "model-v1", [0.1])
        assert cache.size() == 1

        cache.clear()
        assert cache.size() == 0
        assert cache.get("hello", "model-v1") is None

    def test_size(self, cache):
        assert cache.size() == 0
        cache.set("a", "m", [0.1])
        cache.set("b", "m", [0.2])
        assert cache.size() == 2


class TestResponseCache:
    @pytest.fixture
    def cache(self, tmp_path):
        return ResponseCache(cache_dir=str(tmp_path))

    def test_set_and_get(self, cache):
        cache.set("prompt", "response text", "model-v1", 0.7)

        result = cache.get("prompt", "model-v1", 0.7)
        assert result == "response text"

    def test_get_missing(self, cache):
        result = cache.get("nonexistent", "model-v1", 0.7)
        assert result is None

    def test_different_temperatures(self, cache):
        cache.set("prompt", "cold response", "model", 0.0)
        cache.set("prompt", "hot response", "model", 1.0)

        assert cache.get("prompt", "model", 0.0) == "cold response"
        assert cache.get("prompt", "model", 1.0) == "hot response"

    def test_clear(self, cache):
        cache.set("p", "r", "m", 0.7)
        cache.clear()
        assert cache.size() == 0

    def test_size(self, cache):
        assert cache.size() == 0
        cache.set("p1", "r1", "m", 0.7)
        cache.set("p2", "r2", "m", 0.7)
        assert cache.size() == 2
