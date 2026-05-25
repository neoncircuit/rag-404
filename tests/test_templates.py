"""
Tests for prompt templates and few-shot examples.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.prompt_engineering.templates import RAGPromptTemplate
from src.prompt_engineering.few_shot import FewShotRAG


class TestRAGPromptTemplate:
    @pytest.fixture
    def template(self):
        config = {
            "system_prompts": {
                "default": "You are a helpful assistant.",
                "legal": "You are a legal assistant.",
            },
            "rag_template": "Context:\n{context}\n\nQuestion: {query}\n\nAnswer:",
            "rag_with_citations": "Sources:\n{numbered_context}\n\nQ: {query}\n\nA:",
            "conversational": "History:\n{history}\n\nContext:\n{context}\n\nQ: {query}\n\nA:",
        }
        return RAGPromptTemplate(config=config)

    def test_get_system_prompt_default(self, template):
        prompt = template.get_system_prompt()
        assert "helpful assistant" in prompt

    def test_get_system_prompt_domain(self, template):
        prompt = template.get_system_prompt("legal")
        assert "legal" in prompt

    def test_format_rag_prompt(self, template):
        prompt = template.format_rag_prompt("What is HIPAA?", "HIPAA is a law.")
        assert "HIPAA is a law" in prompt
        assert "What is HIPAA" in prompt

    def test_format_with_citations(self, template):
        prompt = template.format_with_citations("Question?", "[1] Source text")
        assert "[1] Source text" in prompt
        assert "Question?" in prompt

    def test_format_conversational(self, template):
        prompt = template.format_conversational(
            "Follow-up?", "Context text", "Previous Q&A"
        )
        assert "Previous Q&A" in prompt
        assert "Context text" in prompt
        assert "Follow-up?" in prompt

    def test_custom_system_prompt(self, template):
        prompt = template.format_rag_prompt(
            "Q?", "Context", system_prompt="Custom system"
        )
        assert "Custom system" in prompt


class TestFewShotRAG:
    @pytest.fixture
    def few_shot(self):
        return FewShotRAG()

    def test_get_qa_examples(self, few_shot):
        examples = few_shot.get_examples("qa")
        assert len(examples) > 0
        assert "context" in examples[0]
        assert "question" in examples[0]
        assert "answer" in examples[0]

    def test_get_legal_examples(self, few_shot):
        examples = few_shot.get_examples("legal")
        assert len(examples) > 0

    def test_get_medical_examples(self, few_shot):
        examples = few_shot.get_examples("medical")
        assert len(examples) > 0

    def test_fallback_to_qa(self, few_shot):
        examples = few_shot.get_examples("nonexistent")
        # Falls back to qa
        assert len(examples) > 0

    def test_format_with_examples(self, few_shot):
        prompt = few_shot.format_with_examples(
            "What is HIPAA?",
            "HIPAA is a law about health data privacy.",
            task_type="qa",
            n_examples=1,
        )
        assert "Example 1:" in prompt
        assert "What is HIPAA?" in prompt
        assert "HIPAA is a law" in prompt
        assert "Answer:" in prompt

    def test_list_task_types(self, few_shot):
        types = few_shot.list_task_types()
        assert "qa" in types
        assert "legal" in types
        assert "medical" in types
        assert "summarization" in types
