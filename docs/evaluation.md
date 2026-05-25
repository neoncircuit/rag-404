# Module 6: Evaluation and Optimization

> **Design Specification** — This document describes the evaluation framework planned for rag-404. The code does not yet exist (see `tasks/todo.md`: "LLM-as-a-judge evaluation pipeline"). This serves as the design reference for future implementation.

## Why Evaluation Matters for Offline Document Summarization

In high-stakes domains like legal and medical document processing, a bad summary isn't just unhelpful — it can be dangerous. A legal summary that omits a key holding misleads the attorney. A medical summary that hallucinates a finding could affect patient care. You cannot improve what you do not measure.

The evaluation challenge for offline RAG is unique: there are no ground truth labels for legal or medical summarization, and cloud-based evaluation APIs (OpenAI, Anthropic) are not an option — the entire system must run locally.

## Evaluation Pipeline

```mermaid
flowchart TD
    subgraph GroundTruth["Ground Truth Creation"]
        A[Select known documents] --> B[Create reference summaries\nby domain experts]
        B --> C[Label relevant chunks\nfor retrieval evaluation]
    end

    subgraph Retrieval["Retrieval Evaluation"]
        D[Run queries] --> E[Compare retrieved chunks\nagainst labeled relevant set]
        E --> F[Precision@K\nRecall@K\nMRR]
    end

    subgraph Generation["Generation Evaluation"]
        G[Generate summaries] --> H[Faithfulness check\nAnswer uses only context?]
        G --> I[Relevance check\nAnswer addresses query?]
        G --> J[Completeness check\nAll key points covered?]
    end

    subgraph Judge["LLM-as-a-Judge"]
        H --> K[Local Mistral scores\nfaithfulness 1-5]
        I --> K
        J --> K
        K --> L[Aggregate scores\nIdentify weak areas]
    end

    GroundTruth --> Retrieval
    Retrieval --> Generation
    Generation --> Judge
```

## Retrieval Metrics

These metrics evaluate how well the system finds the right chunks, using a small labeled test set created from known documents.

### Precision@K

Of the top-K retrieved chunks, how many are actually relevant?

```python
def precision_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
    """
    Calculate precision at K.

    Args:
        retrieved_ids: List of chunk IDs returned by the retriever, ranked by score.
        relevant_ids: Set of chunk IDs labeled as relevant by a domain expert.
        k: Number of top results to evaluate.

    Returns:
        Fraction of top-K results that are relevant (0.0 to 1.0).
    """
    top_k = retrieved_ids[:k]
    if not top_k:
        return 0.0
    return len(set(top_k) & relevant_ids) / len(top_k)
```

### Recall@K

Of all relevant chunks in the collection, how many were retrieved?

```python
def recall_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
    """
    Calculate recall at K.

    Args:
        retrieved_ids: List of chunk IDs returned by the retriever, ranked by score.
        relevant_ids: Set of chunk IDs labeled as relevant by a domain expert.
        k: Number of top results to evaluate.

    Returns:
        Fraction of all relevant chunks found in top-K results (0.0 to 1.0).
    """
    top_k = retrieved_ids[:k]
    if not relevant_ids:
        return 0.0
    return len(set(top_k) & relevant_ids) / len(relevant_ids)
```

### Mean Reciprocal Rank (MRR)

How high does the first relevant result rank? Averages across multiple queries.

```python
def mrr(queries_results: list[list[str]], queries_relevant: list[set[str]]) -> float:
    """
    Calculate Mean Reciprocal Rank across multiple queries.

    Args:
        queries_results: List of retrieved ID lists, one per query.
        queries_relevant: List of relevant ID sets, one per query.

    Returns:
        Average reciprocal rank across all queries (0.0 to 1.0).
    """
    total = 0.0
    for retrieved, relevant in zip(queries_results, queries_relevant):
        for rank, doc_id in enumerate(retrieved, start=1):
            if doc_id in relevant:
                total += 1.0 / rank
                break
    return total / len(queries_results) if queries_results else 0.0
```

### Creating a Labeled Test Set

For legal documents, label the chunks that contain key holdings, statutes cited, and party arguments. For medical records, label chunks with specific diagnoses, medications, and treatment plans. Even 20-50 labeled query-chunk pairs provide a meaningful signal.

## Generation Quality Metrics

### Faithfulness

Does the generated answer use only information from the retrieved context? This is the most critical metric for legal and medical summarization — any statement not grounded in the source documents is a potential hallucination.

### Relevance

Does the answer actually address the user's question? A faithful but irrelevant answer is not useful.

### Completeness

For summarization tasks specifically: does the map-reduce output cover all key points from the original document? Omitting a legal holding or a medical finding is a quality failure even if everything stated is accurate.

## LLM-as-a-Judge

Since ground truth summaries are expensive to create and cloud APIs are not available, rag-404 will use the same local LLM (Mistral) to score generated answers. This is the **LLM-as-a-judge** pattern.

```mermaid
flowchart LR
    A[Generated Summary] --> B[Judge Prompt\nScore faithfulness 1-5]
    C[Retrieved Context] --> B
    B --> D[Score: 4/5\n'One claim not found\nin context']
```

### Judge Prompt Template

The judge receives the generated answer and the source context, then scores on specific criteria:

```yaml
# Future: config/prompt_templates.yaml addition
judge_faithfulness: |
  You are an evaluation judge. Score the following answer on faithfulness.

  Faithfulness means every claim in the answer is supported by the context.

  Context:
  {context}

  Answer:
  {answer}

  Score (1-5):
  1 = Most claims are unsupported
  2 = Several claims are unsupported
  3 = Some claims unsupported, most supported
  4 = Nearly all claims supported, minor gaps
  5 = Every claim is directly supported by the context

  Respond with only the number and one sentence explaining your score.
```

### Limitations

The judge model has its own biases and may miss subtle hallucinations. For legal and medical domains, human review remains the gold standard. LLM-as-a-judge provides a scalable first-pass filter, not a replacement for expert review.

## RAGAS: The Academic Framework

RAGAS (Retrieval Augmented Generation Assessment) is the standard academic framework for RAG evaluation, providing metrics like context precision, context recall, faithfulness, and answer relevance. This project uses a simpler local approach because:

- **No cloud dependencies**: RAGAS typically uses OpenAI for evaluation, which violates the offline constraint
- **Focused scope**: rag-404 targets document summarization, not general QA, so fewer metrics are needed
- **Consumer hardware**: the evaluation pipeline must run on the same machine as the LLM and embedding model

## Implementation Roadmap

This is tracked in `tasks/todo.md` as "LLM-as-a-judge evaluation pipeline":

1. Build labeled test sets from 5-10 known legal and medical documents
2. Implement retrieval metrics (Precision@K, Recall@K, MRR) as `src/rag/evaluator.py`
3. Implement faithfulness/relevance/completeness scoring via judge prompts
4. Integrate with MLFlow for experiment tracking (see `tasks/todo.md`: "MLFlow integration")
5. Add evaluation results to the Streamlit sidebar for real-time quality feedback

## References

- **RAGAS** - Es, S. et al. (2024). *RAGAS: Automated Evaluation of Retrieval Augmented Generation.* [arXiv:2309.15217](https://arxiv.org/abs/2309.15217) | [GitHub](https://github.com/explodinggradients/ragas)
- **LLM-as-a-Judge** - Zheng, L. et al. (2023). *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena.* NeurIPS 2023. [arXiv:2306.05685](https://arxiv.org/abs/2306.05685)
- **Faithfulness in RAG** - Shuster, K. et al. (2021). *Retrieval Augmentation Reduces Hallucination in Conversation.* EMNLP 2021. [arXiv:2104.07567](https://arxiv.org/abs/2104.07567)
- **Evaluation Metrics for IR** - Manning, C.D. et al. (2008). *Introduction to Information Retrieval.* Cambridge University Press. [Book](https://nlp.stanford.edu/IR-book/)
