# Setup Guide

## System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| OS | Windows 10, macOS 12, Ubuntu 20.04 | Latest stable |
| Python | 3.10 | 3.11+ |
| Node.js + pnpm | 24 + 10.28 (web page build/dev mode) | Latest 24.x + pnpm 10.28 |
| RAM | 8 GB | 16 GB |
| Disk Space | 10 GB (for models) | 20 GB |
| CPU | 4 cores | 8+ cores |
| GPU | Not required | NVIDIA with CUDA (optional) |

## Installation

Updating a clone from before December 2026: the virtual environment moved to `apps/backend-py/.venv`. After `git pull`, run `direnv allow` once in the repo root, then `./run.sh`, which builds the new environment. Delete the old `.venv` in the repo root once the app runs.

### One-Command Setup (Recommended for WSL/Linux)

The setup script handles everything: virtual environment, dependencies, Ollama installation, model download, direnv configuration, and GPU setup.

```bash
./setup.sh
```

This runs `python apps/backend-py/scripts/setup.py --full`, which:
1. Creates `apps/backend-py/.venv` and installs all Python dependencies
2. Installs Ollama (Linux/WSL only) if not present
3. Pulls the default model from `config/model_config.yaml` (currently `qwen2.5:7b`)
4. Installs and configures direnv for auto-activating `.venv` on `cd`
5. Adds `OLLAMA_NUM_GPU=99` to `.env` if an NVIDIA GPU is detected

After setup completes, restart your shell (for direnv) and launch the app:

```bash
./run.sh
```

### Minimal Setup (CI or Existing Environment)

If you only need the Python environment (e.g., for CI or if Ollama is already configured) (run inside `apps/backend-py/`):

```bash
python scripts/setup.py
```

Available flags:

| Flag | Effect |
|------|--------|
| `--full` | Full setup including Ollama, models, direnv, GPU config |
| `--check` | Check-only mode, makes no changes |
| `--skip-venv` | Skip virtual environment creation |
| `--skip-install` | Skip dependency installation |

### Manual Activation (if not using direnv)

Activate on Linux/macOS/WSL (run inside `apps/backend-py/`):
```bash
source .venv/bin/activate
```

Activate on Windows (run inside `apps/backend-py/`):
```bash
.venv\Scripts\activate
```

### Alternative Backend: llama.cpp

If you prefer direct GGUF model loading instead of Ollama:

Install the C++ build tools required to compile llama-cpp-python (Ubuntu/Debian):
```bash
sudo apt-get install build-essential cmake
```

Install the C++ build tools required to compile llama-cpp-python (macOS):
```bash
brew install cmake
```

Windows requires Visual Studio Build Tools with C++ workload.

Then download a GGUF model (run inside `apps/backend-py/`):
```bash
python scripts/download_models.py
```

Edit `config/model_config.yaml` to set the backend:
```yaml
backend: "llama_cpp"  # instead of "ollama"
```

### Verify Installation

Run the environment check to verify Python, dependencies, and system resources (run inside `apps/backend-py/`):

```bash
python scripts/setup_environment.py
```

### Verify MLflow Connectivity (Optional)

If you have the shared MLflow container running, verify rag-404 can reach it (run inside `apps/backend-py/`):

```bash
python scripts/test_mlflow_connection.py
```

This checks connectivity and lists existing experiments. On success, you'll see the `rag-404` experiment created automatically. The MLflow UI is available at `http://localhost:5000`.

### Evaluation Judge Backends (Optional)

The evaluation pipeline uses LLM-as-a-judge scoring. It works with the local Ollama judge out of the box. For cloud judge backends (Gemini, Anthropic), add API keys to `.env`:

```bash
# In .env — only needed for cloud judge comparison
GOOGLE_API_KEY=your-key-here
ANTHROPIC_API_KEY=your-key-here
```

#### Setting up the Gemini judge

The Gemini judge is optional and off by default. It sends questions, retrieved passages and answers to Google, so never use it on confidential documents.

1. Create an API key in [AI Studio](https://aistudio.google.com/apikey)
2. Add the key to your `.env` file as `GOOGLE_API_KEY`

To bill through Google Cloud instead, set `use_vertex_ai: true` in the `gemini` section of `config/model_config.yaml` and use a [Vertex AI Express Mode](https://console.cloud.google.com/vertex-ai) key. An AI Studio key is rejected there with a 403 error.

The `google-genai` and `anthropic` packages are listed in `requirements.txt` and installed automatically. If they fail to install, the Ollama judge still works — cloud backends degrade gracefully.

### Launch

Start the finished web app on `http://127.0.0.1:8404` (repairs the environment, starts Ollama and builds the page if it changed; Node 24 and pnpm are needed to build or repair the page):
```bash
./run.sh
```

Start it for a demo, see [Prepare a demo](#prepare-a-demo):
```bash
./run.sh --demo
```

Start the API on 8404 and the live page on `http://127.0.0.1:8405` with reload (always needs Node 24 and pnpm):
```bash
./run.sh --dev
```

Validate/repair the environment without launching (also checks frontend packages, does not build):
```bash
./run.sh --check
```

Before every launch, `run.sh` imports each package the app needs and repairs what fails:

```mermaid
flowchart TD
    A[run.sh] --> B{.venv runs?}
    B -- no --> C[Move it to .venv.broken-date, build a new one]
    B -- yes --> D{Every package imports and is new enough?}
    C --> D
    D -- yes --> E[Launch]
    D -- missing or outdated --> F[Install it]
    D -- corrupted --> G[Reinstall the same version]
    F --> D
    G --> D
    D -- cannot be repaired --> H[Stop and list what is broken]
```

Repairs need the internet; a healthy environment starts offline. The optional `llama-cpp-python` backend is not checked.

For the web page, `run.sh` also restores `apps/frontend-ts/node_modules` from the lockfile when the folder is missing or its lock differs, and runs `next --version`; if Next still fails it repeats the install once with `--force`. When everything works, no network is used. The page is rebuilt only when a hash of its sources, config and lockfile (not tests) differs from the last successful build or `out/index.html` is missing. Without Node or pnpm, an existing built page is still served with a warning; otherwise the launcher stops and says what to install. A port already in use stops web or dev start with a message naming the port and `WEB_PORT`. In `--dev`, stopping either server or pressing Ctrl+C stops both.

Or start the server directly (needs the active virtual environment, a running Ollama and a built page) (run inside `apps/backend-py/`):
```bash
python -m api
```

Or start the web app with Docker Compose on `http://127.0.0.1:8404` (the image contains the built page, starts `python -m api --container` and checks `/api/health`):
```bash
docker compose up
```

Compose publishes only `127.0.0.1`; inside the container the API listens on `0.0.0.0` via `--container`, and reaches Ollama on the host at `http://host.docker.internal:11434`.

### Prepare a demo

`./run.sh --demo` starts the app, then `scripts/prepare_demo.py` gets it ready through the app's own API:

```mermaid
flowchart LR
    A[Wait for the models] --> B[Open the collection demo]
    B --> C[Add the sample article]
    C --> D[Ask one question]
    D --> E[Store the article again for the full setup, ask once]
    E --> F[Ollama keeps the model for 3 hours]
    F --> G[Demo ready]
```

- Do this before the audience is there, and open the page after "Demo ready". The first start of the day is the slowest.
- The sample is `data/samples/1487-1994-sjls-jul-171.pdf`. It is not in git, so copy it there yourself.
- What to ask and say is in [demo_script.md](demo_script.md).
- This start also sets `REFUSE_INJECTION=true`, so questions that order the app to ignore the documents are refused. A normal start follows `security.query.refuse_injection` in `config/model_config.yaml` (off). This is only where the **Block suspicious questions** switch beside the Send button starts.
- The second copy is the collection `demo-full`. It makes the **Compare** view appear while `demo` is open. If it cannot be made, you get a warning and the rest of the demo works. Adding or deleting a document in `demo` hides the view until the next `--demo`. A document deleted in `demo` stays in `demo-full`, so delete that collection too when you clean up.
- Other collections are not changed. If `demo` holds a document other than the sample, the script stops with "Demo NOT ready" and the app keeps running.
- After a restart the app opens `default` again. Use `--demo` again, or prepare the running app, also one in Docker (run inside `apps/backend-py/`):

```bash
python scripts/prepare_demo.py
```

Free the GPU memory after the demo:

```bash
ollama stop qwen2.5:7b
```

## Model Downloads

### Download Test Documents (Optional)

Download public domain court opinions and government medical documents for testing the pipeline (run inside `apps/backend-py/`):

```bash
python scripts/download_test_docs.py
```

Files are saved to `data/test_documents/` and skipped if already present. See `docs/testing_with_real_documents.md` for the full testing guide including automated tests and manual questions in the web page.

### Using Ollama

List your installed models:
```bash
ollama list
```

Pull Qwen 2.5 7B (default after domain eval; good balance for 8–16 GB RAM):
```bash
ollama pull qwen2.5:7b
```

Pull Mistral (alternative 7B):
```bash
ollama pull mistral
```

Pull Phi (smaller, for limited RAM):
```bash
ollama pull phi
```

Pull Llama 3 (Meta's latest, best quality):
```bash
ollama pull llama3
```

### Using GGUF Files Directly

Download quantized models from Hugging Face and place them in the `models/` directory (run inside `apps/backend-py/`):

```bash
python scripts/download_models.py
```

## Security Configuration

RAG-404 includes a 4-layer security defense against prompt injection. It is **enabled by default** and requires no configuration to start using.

All security settings are in `config/model_config.yaml` under the `security:` section. The master `security.enabled` flag controls all layers:

```yaml
security:
  enabled: true   # Set to false to disable all security layers
```

Each layer can be independently toggled:

| Layer | Config Key | Default | What it does |
|-------|-----------|---------|-------------|
| Ingestion validation | `security.ingestion` | enabled | Strips HTML, hidden Unicode; scores injection patterns |
| Retrieval filtering | `security.retrieval` | enabled | Sanitizes retrieved chunks; drops suspicious content |
| Context hardening | `security.context_assembly` | enabled | Wraps context in untrusted tags; security framing |
| Output validation | `security.output` | enabled | Checks responses for injection influence |

Security events are logged to `data/security_audit.log` in JSONL format. Set `security.audit.log_clean_content: true` to also log content that passes validation (useful for tuning thresholds).

## Optional OCR for scanned PDFs

Default PDF extraction uses **pypdf** only. Scanned or image-based PDFs often produce empty or sparse text; the loader surfaces this as a quality `critical` or `warning` status.

Optional local OCR (Tesseract via `ocrmypdf`) is **off by default** and is not part of the base Docker image or `requirements.txt`.

```mermaid
flowchart TD
    A[PDF file] --> B[pypdf extract]
    B --> C{Quality check}
    C -->|ok| D[Index page text]
    C -->|warning / critical| E{OCR enabled + trigger matches?}
    E -->|no| F[Keep pypdf text + warn user]
    E -->|yes| G[Optional Tesseract / ocrmypdf]
    G --> H[Re-extract searchable PDF]
    H --> D
    F --> I[See setup guide OCR section]
```

### When quality warnings mean you need OCR

| Status | Typical cause | What to do |
|--------|---------------|------------|
| `critical` | No extractable text (scan / image PDF) | Enable optional OCR or preprocess offline before ingest |
| `warning` (sparse chars/page) | Weak or partial text layer | Try OCR if retrieval answers are empty |
| `warning` (partial pages) | Some pages are images | OCR or replace those pages with text PDFs |
| `ok` | Dense digital text | No OCR needed |

**Preview** under Documents in the web page and `scripts/diagnose_rag.py` show the same signals.

### Install the optional Tesseract path (CPU-friendly)

Install the Tesseract system binary (Ubuntu/Debian/WSL):

```bash
sudo apt-get update && sudo apt-get install -y tesseract-ocr
```

Install the Tesseract system binary (macOS):

```bash
brew install tesseract
```

On Windows, install [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) and ensure `tesseract` is on your `PATH`.

Install the optional Python package into the project venv (run inside `apps/backend-py/`):

```bash
source .venv/bin/activate
pip install -r requirements-ocr.txt
```

Or install via the setuptools extra (run inside `apps/backend-py/`):

```bash
pip install -e ".[ocr]"
```

### Enable OCR in config

Edit `config/model_config.yaml`:

```yaml
ingestion:
  ocr:
    enabled: true
    backend: tesseract
    trigger: on_critical   # on_critical | on_warning | always
    language: eng
```

| Key | Default | Meaning |
|-----|---------|---------|
| `ingestion.ocr.enabled` | `false` | Master switch; default stack unchanged when false |
| `ingestion.ocr.backend` | `none` | Use `tesseract` after installing optional deps |
| `ingestion.ocr.trigger` | `on_critical` | When to run OCR relative to quality status |
| `ingestion.ocr.language` | `eng` | Tesseract language code(s), e.g. `eng+fra` |

### Future optional GPU path (not wired)

[Baidu Unlimited-OCR](https://github.com/baidu/Unlimited-OCR) (MIT, offline after model download) may help multi-column/table PDFs, but it pulls a heavy torch / Transformers (and optionally vLLM) stack. It is **not** implemented in rag-404, not in default dependencies, and not in Docker. Treat it as a future optional GPU experiment only.

## Troubleshooting

### "llama-cpp-python failed to install"
You need a C++ compiler. See Step 3 above.

### "Cannot connect to Ollama"
Make sure Ollama is running:
```bash
ollama serve
```

### "Out of memory"
Try a smaller model or lower quantization:
- Switch from `qwen2.5:7b` to `phi` in Ollama
- Use Q4_K_M instead of Q5_K_M for GGUF files
- Reduce `n_ctx` in `config/model_config.yaml`

### "Slow generation"
- Increase `n_threads` in config to match your CPU cores
- If you have an NVIDIA GPU, set `n_gpu_layers: -1` to offload to GPU

### WSL stops or hangs during long runs

WSL gets half of the computer's memory and little swap. When both are full, the model becomes very slow, new terminals do not open, and WSL can stop. Show what the last start of WSL logged about memory:

```bash
journalctl -k -b -1 --no-pager | grep -i "page allocation failure\|out of memory" | tail
```

- **Raise the swap.** Put this in `C:\Users\<you>\.wslconfig`, then run `wsl --shutdown` in PowerShell:

```ini
[wsl2]
swap=8GB
```

- **Shrink MLflow** if it runs in a container: start it with `--workers 1` and `MLFLOW_SERVER_ENABLE_JOB_EXECUTION=false`. Logging runs does not need its background jobs.

### GPU Not Used in WSL2 (Ollama runs CPU-only)

Symptoms: generation is slow, `size_vram: 0B` in the Ollama API response.

**Step 1** — Force GPU layers when starting Ollama:
```bash
OLLAMA_NUM_GPU=99 ollama serve
```

The launcher (`run.sh`) automatically sets this when it starts Ollama.

**Step 2** — If the GPU is still not detected, check the Ollama startup log:
```bash
OLLAMA_DEBUG=1 ollama serve 2>&1 | head -30
```

Look for `library=cuda` (GPU) vs `library=cpu`. If you see `library=cpu` despite having an NVIDIA GPU and CUDA installed, Ollama's CUDA runner is missing.

**Step 3** — Reinstall Ollama to restore the CUDA runner at `/usr/local/lib/ollama`:
```bash
sudo apt-get install -y zstd
curl -fsSL https://ollama.com/install.sh | sh
```

**Step 4** — Verify GPU is in use after sending a query:
```bash
curl -s http://localhost:11434/api/ps | python3 -m json.tool
```

The `size_vram` field should be non-zero (e.g., `5.0 GiB`) when a model is actively loaded on GPU.

> **WSL2 note:** Do not install Ollama on both Windows and WSL — they maintain separate model stores and you will double your disk usage. Pick one environment (WSL recommended for GPU access) and use it exclusively.
