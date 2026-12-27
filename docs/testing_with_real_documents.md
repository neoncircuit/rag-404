# Testing with Real Documents

Guide for testing the RAG-404 pipeline with real court and medical documents, both via the automated test suite and manually through the web page.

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

Run inside `apps/backend-py/`:

```bash
python scripts/download_test_docs.py
```

This downloads:
- **Legal**: Marbury v. Madison, Brown v. Board of Education, Miranda v. Arizona (public domain court opinions)
- **Medical**: CDC Hand Hygiene Guideline (US government work, public domain)

Files are saved to `data/test_documents/`. The script is idempotent — re-running skips existing files.

---

## Automated Testing

### Run the full integration test suite

Run inside `apps/backend-py/`:

```bash
pytest tests/test_real_documents.py -v -m integration
```

This runs all tests against synthetic fixtures (always available) and downloaded documents (if present):

- **TestDocumentIngestion** — verifies all documents load and produce multiple chunks
- **TestRetrievalQuality** — validates queries retrieve from the correct source document
- **TestDomainPrompts** — checks legal/medical system prompts generate appropriate responses
- **TestQualityReport** — prints a comprehensive quality report with scores and keyword hit rates

### Run with verbose output to see the quality report

Run inside `apps/backend-py/`:

```bash
pytest tests/test_real_documents.py -v -m integration -s
```

### Verify existing tests are unaffected

Run inside `apps/backend-py/`:

```bash
pytest tests/ -v -k "not integration"
```

---

### Legal evaluation

Run the verified legal golden set with the local Ollama judge (run inside `apps/backend-py/`):

```bash
python scripts/run_eval.py --domain legal --configs basic,full
```

For a short smoke run (run inside `apps/backend-py/`):

```bash
python scripts/run_eval.py --domain legal --configs basic,full --limit 1
```

Cloud judges are opt-in (run inside `apps/backend-py/`):

```bash
python scripts/run_eval.py --domain legal --configs basic,full --judge-backend gemini
```

```mermaid
flowchart LR
    A[run_eval.py] --> B[Load legal golden set]
    B --> C[Preflight local/cloud judge]
    C --> D[Run basic and full temporary stores]
    D --> E[Write evaluation JSON]
```

### Medical evaluation

A medical run requires `data/eval/medical_golden.jsonl`. Until that file exists, the runner exits 1 and names the missing golden file. Run inside `apps/backend-py/`:

```bash
python scripts/run_eval.py --domain medical --configs basic,full
```

The output is the same JSON structure as a Legal run, written under `data/outputs/eval/`.

---

## Manual Testing in the Web Page

### 1. Start the app

```bash
./run.sh
```

To validate and repair the environment without launching:

```bash
./run.sh --check
```

### 2. Upload documents

On `http://127.0.0.1:8404`:
1. Open **Documents** at the top right of the page
2. Choose files from:
   - `tests/fixtures/documents/` — synthetic mock documents
   - `data/test_documents/` — downloaded public domain documents
3. Click **Add**

If a PDF shows a warning about missing or sparse text in **Preview**, the file may be scanned or image-based. See [Optional OCR for scanned PDFs](setup_guide.md#optional-ocr-for-scanned-pdfs) before indexing.

### 3. Select a domain prompt

In **Domain** under **Settings**, choose:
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
| Empty answers on a court PDF | Inside `apps/backend-py/`, run `python scripts/diagnose_rag.py path/to/doc.pdf` and check extraction quality first |
