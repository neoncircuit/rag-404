# Testing with Real Documents

Guide for testing the RAG-404 pipeline with real court and medical documents, both via the automated test suite and manually through the Streamlit app.

---

## Setup

### 1. Ensure Ollama is running with a model loaded

```bash
# Start Ollama (if not already running)
ollama serve

# Pull a model if needed
ollama pull llama3.2
```

### 2. Download public domain test documents

```bash
# From project root
python scripts/download_test_docs.py
```

This downloads:
- **Legal**: Marbury v. Madison, Brown v. Board of Education, Miranda v. Arizona (public domain court opinions)
- **Medical**: CDC Hand Hygiene Guideline (US government work, public domain)

Files are saved to `data/test_documents/`. The script is idempotent — re-running skips existing files.

---

## Automated Testing

### Run the full integration test suite

```bash
pytest tests/test_real_documents.py -v -m integration
```

This runs all tests against synthetic fixtures (always available) and downloaded documents (if present):

- **TestDocumentIngestion** — verifies all documents load and produce multiple chunks
- **TestRetrievalQuality** — validates queries retrieve from the correct source document
- **TestDomainPrompts** — checks legal/medical system prompts generate appropriate responses
- **TestQualityReport** — prints a comprehensive quality report with scores and keyword hit rates

### Run with verbose output to see the quality report

```bash
pytest tests/test_real_documents.py -v -m integration -s
```

### Verify existing tests are unaffected

```bash
pytest tests/ -v -k "not integration"
```

---

### Legal evaluation

The legal-domain evaluation script ingests the sample legal article (a case comment) in `data/samples/1487-1994-sjls-jul-171.pdf` and scores the pipeline on a set of legal queries.

```bash
python scripts/eval_legal.py
```

The default judge is the local Ollama backend, so the run stays offline. You can optionally select a cloud judge:

```bash
python scripts/eval_legal.py --judge-backend gemini --judge-model gemini-2.5-flash
```

Run only selected configurations:

```bash
python scripts/eval_legal.py --configs basic,full
```

#### What the output means

For each configuration the script prints:

- **Keywords hit** — how many expected keywords appeared in the generated answer.
- **Sources count** — number of retrieved chunks used as context.
- **Faithfulness / Relevance / Completeness** — judge scores on a 1–5 scale.
- **Totals** — summed scores across all queries for quick comparison.

The comparison table at the end lets you see which chunking strategy, retrieval mode, or system prompt produces the most faithful answers for legal text.

```mermaid
flowchart LR
    A[scripts/eval_legal.py] --> B[Ingest court document]
    B --> C[Run legal query set]
    C --> D[LLM-as-a-judge scores]
    D --> E[Comparison table]
```

### Medical evaluation

The medical-domain evaluation script ingests two CDC public domain documents (opioid prescribing guideline and antibiotic resistance threats summary) and scores the pipeline on treatment, findings, and summary queries.

```bash
python scripts/eval_medical.py
```

The default judge is the local Ollama backend, so the run stays offline. You can optionally select a cloud judge:

```bash
python scripts/eval_medical.py --judge-backend gemini --judge-model gemini-2.5-flash
```

Run only selected configurations:

```bash
python scripts/eval_medical.py --configs "Qwen Basic"
```

#### What the output means

For each configuration the script prints:

- **Keywords hit** — how many expected keywords appeared in the generated answer.
- **Sources count** — number of retrieved chunks used as context.
- **Faithfulness / Relevance / Completeness** — judge scores on a 1–5 scale.
- **Totals** — summed scores across all queries for quick comparison.

The comparison table at the end lets you see whether sentence chunking or the full feature stack (recursive chunking + hybrid + reranking + HyDE) produces more faithful answers for medical guideline text.

```mermaid
flowchart LR
    A[scripts/eval_medical.py] --> B[Ingest CDC guideline documents]
    B --> C[Run medical query set]
    C --> D[LLM-as-a-judge scores]
    D --> E[Comparison table]
```

---

## Manual Testing via Streamlit

### 1. Start the app

```bash
./run.sh
```

To validate and repair the environment without launching:

```bash
./run.sh --check
```

### 2. Upload documents

In the sidebar:
1. Expand "Upload Documents"
2. Select files from:
   - `tests/fixtures/documents/` — synthetic mock documents
   - `data/test_documents/` — downloaded public domain documents
3. Click "Ingest Documents"

If a PDF shows a **critical** or **warning** extraction status in **Preview extraction**, the file may be scanned or image-based. See [Optional OCR for scanned PDFs](setup_guide.md#optional-ocr-for-scanned-pdfs) before indexing.

### 3. Select a domain prompt

In Settings, choose:
- **Legal** — for court/contract queries
- **Medical** — for clinical/guideline queries

### 4. Test queries

#### Employment Contract (`mock_employment_contract.txt`)

| Query | Expected answer contains |
|-------|------------------------|
| What is the employee's annual salary? | $150,000 |
| How long is the non-compete period? | 12 months |
| What benefits does the contract provide? | health, dental, 401(k) |
| Under what conditions can the employer terminate without cause? | 30 days written notice |
| What is the equity compensation? | 25,000 shares, 4-year vesting |

#### Motion to Dismiss (`mock_motion_to_dismiss.txt`)

| Query | Expected answer contains |
|-------|------------------------|
| What are the grounds for the motion to dismiss? | failure to state a claim, statute of limitations, lack of jurisdiction |
| What rule is cited in the first argument? | Rule 12(b)(6) |
| Who are the parties in this case? | Smith v. Acme Global Industries |
| What was the alleged incident? | slipped and fell on wet floor |

#### Discharge Summary (`mock_discharge_summary.txt`)

| Query | Expected answer contains |
|-------|------------------------|
| What was the primary diagnosis? | community-acquired pneumonia |
| What antibiotics was the patient prescribed at discharge? | amoxicillin 875mg |
| When should the patient follow up? | within 7 days |
| What imaging was performed? | chest X-ray |
| How long was the hospital stay? | 7 days (Feb 10-17) |

#### Clinical Guideline (`mock_clinical_guideline.txt`)

| Query | Expected answer contains |
|-------|------------------------|
| What is the first-line treatment for Stage 1 hypertension? | thiazide diuretics, ACE inhibitors |
| What blood pressure defines Stage 2 hypertension? | 140/90 mmHg |
| What lifestyle modifications are recommended? | DASH diet, sodium reduction, exercise |
| How often should Stage 2 patients be monitored after medication change? | 1 month, then every 2-3 months |
| What medications are contraindicated in pregnancy? | ACE inhibitors, ARBs |

#### Downloaded Court Opinions (if available)

| Document | Suggested query |
|----------|----------------|
| Marbury v. Madison | What was the central holding of Marbury v. Madison? |
| Brown v. Board | What did the court rule about separate educational facilities? |
| Miranda v. Arizona | What rights must be read to a person in custody? |

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Ollama connection error | Ensure `ollama serve` is running on localhost:11434 |
| No models available | Run `ollama pull llama3.2` |
| Embedding model download | First run downloads ~90MB Sentence Transformer model; subsequent runs use cache |
| Low retrieval scores | Try lowering the confidence threshold in Settings (default: 0.3) |
| Slow first query | Embedding model loads lazily; first query is slower |
| Download script failures | Check network connectivity; tests work fine with just synthetic fixtures |
| PDF extraction critical/warning | Scanned PDFs need OCR — see [Optional OCR](setup_guide.md#optional-ocr-for-scanned-pdfs) |
| Empty answers on a court PDF | Run `python scripts/diagnose_rag.py path/to/doc.pdf` and check extraction quality first |
