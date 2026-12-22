"""
Few-shot examples for RAG tasks.
"""

from src.utils.logger import get_logger

logger = get_logger(__name__)

# Pre-built few-shot examples for different RAG task types
EXAMPLE_SETS = {
    "qa": [
        {
            "context": "HIPAA was enacted in 1996 to protect patient health information from being disclosed without consent.",
            "question": "When was HIPAA enacted?",
            "answer": "HIPAA was enacted in 1996. According to the provided context, it was created to protect patient health information from unauthorized disclosure.",
        },
        {
            "context": "The court ruled that electronic health records fall under HIPAA's definition of protected health information.",
            "question": "Are electronic health records protected by HIPAA?",
            "answer": "Yes, according to the court ruling referenced in the context, electronic health records fall under HIPAA's definition of protected health information.",
        },
    ],
    "summarization": [
        {
            "context": "The new policy requires all employees to complete annual cybersecurity training. Failure to complete training by December 31 results in account suspension. Training covers phishing awareness, password management, and data handling procedures.",
            "question": "Summarize the cybersecurity training policy.",
            "answer": "The policy mandates annual cybersecurity training for all employees covering phishing, passwords, and data handling. Non-completion by year-end leads to account suspension.",
        },
    ],
    "legal": [
        {
            "context": "Section 164.502(a) of HIPAA states that a covered entity may not use or disclose protected health information except as permitted by this subpart.",
            "question": "What does Section 164.502(a) say about PHI disclosure?",
            "answer": "Section 164.502(a) establishes the general rule that covered entities may not use or disclose protected health information (PHI) unless specifically permitted under the relevant subpart of the regulation. [Source: Section 164.502(a)]",
        },
    ],
    "medical": [
        {
            "context": "Patient presented with BP 140/90, BMI 28.5, and fasting glucose 110 mg/dL. Family history of type 2 diabetes. Recommended lifestyle modifications and follow-up in 3 months.",
            "question": "What were the key findings in this patient visit?",
            "answer": "Key findings: elevated blood pressure (140/90), overweight status (BMI 28.5), and borderline fasting glucose (110 mg/dL). Combined with family history of type 2 diabetes, lifestyle modifications were recommended with a 3-month follow-up. Note: This is for informational purposes only.",
        },
    ],
}


class FewShotRAG:
    """
    Provide few-shot examples for RAG tasks.

    Few-shot examples show the LLM the expected format and style
    of answers, improving response quality.
    """

    def get_examples(self, task_type: str = "qa") -> list[dict]:
        """
        Get few-shot examples for a task type.

        Args:
            task_type: One of "qa", "summarization", "legal", "medical".

        Returns:
            List of example dicts with context, question, answer keys.
        """
        return EXAMPLE_SETS.get(task_type, EXAMPLE_SETS["qa"])

    def format_with_examples(
        self,
        query: str,
        context: str,
        task_type: str = "qa",
        n_examples: int = 2,
    ) -> str:
        """
        Create a prompt with few-shot examples followed by the actual query.

        Args:
            query: The actual user question.
            context: Retrieved context for the question.
            task_type: Type of task for example selection.
            n_examples: Number of examples to include.

        Returns:
            Formatted prompt with examples.
        """
        examples = self.get_examples(task_type)[:n_examples]

        parts = ["Here are some examples of how to answer questions based on context:\n"]

        for i, ex in enumerate(examples, 1):
            parts.append(f"Example {i}:")
            parts.append(f"Context: {ex['context']}")
            parts.append(f"Question: {ex['question']}")
            parts.append(f"Answer: {ex['answer']}")
            parts.append("")

        parts.append("Now answer the following question:")
        parts.append(f"Context: {context}")
        parts.append(f"Question: {query}")
        parts.append("Answer:")

        return "\n".join(parts)

    def list_task_types(self) -> list[str]:
        """
        List available task types.

        Returns:
            List of task type names.
        """
        return list(EXAMPLE_SETS.keys())
