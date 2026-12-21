#!/usr/bin/env bash
# RAG-404 launcher: validates/repairs the environment and starts the Streamlit app.
#
# Usage:
#   ./run.sh        # launch the app
#   ./run.sh --check # validate/repair only, do not launch

set -euo pipefail

# ── Locate project root ─────────────────────────────────────────────────────
PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_ROOT"

# ── Parse options ───────────────────────────────────────────────────────────
CHECK_MODE=false
if [[ "${1:-}" == "--check" ]]; then
    CHECK_MODE=true
fi

# ── Helpers ─────────────────────────────────────────────────────────────────
info() {
    echo -e "\033[96m[INFO]\033[0m $1"
}

ok() {
    echo -e "\033[92m[OK]\033[0m $1"
}

warn() {
    echo -e "\033[93m[WARN]\033[0m $1"
}

error() {
    echo -e "\033[91m[ERROR]\033[0m $1" >&2
}

# ── Find Python 3.10+ ───────────────────────────────────────────────────────
PYTHON=""
for py in python3.12 python3.11 python3.10 python3 python; do
    if command -v "$py" &>/dev/null; then
        version=$("$py" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || true)
        if [[ -n "$version" ]]; then
            major=${version%%.*}
            minor=${version#*.}
            if [[ "$major" -ge 3 && "$minor" -ge 10 ]]; then
                PYTHON="$py"
                break
            fi
        fi
    fi
done

if [[ -z "$PYTHON" ]]; then
    error "Python 3.10+ is required. Install it first."
    exit 1
fi
ok "Using $PYTHON ($($PYTHON --version))"

VENV_DIR="$PROJECT_ROOT/.venv"
VENV_PYTHON="$VENV_DIR/bin/python"

# ── Ensure virtual environment exists ───────────────────────────────────────
if [[ ! -x "$VENV_PYTHON" ]]; then
    info "Virtual environment not found at $VENV_DIR — creating..."
    "$PYTHON" -m venv "$VENV_DIR"
    ok "Virtual environment created"
else
    ok "Virtual environment found"
fi

# ── Ensure core dependencies are importable ─────────────────────────────────
CORE_IMPORTS=(
    streamlit
    ollama
    yaml
    chromadb
    sentence_transformers
    psutil
)

needs_install=false
for mod in "${CORE_IMPORTS[@]}"; do
    if ! "$VENV_PYTHON" -c "import $mod" &>/dev/null; then
        warn "Missing dependency: $mod"
        needs_install=true
    fi
done

if [[ "$needs_install" == true ]]; then
    info "Installing/upgrading dependencies from requirements.txt..."
    "$VENV_PYTHON" -m pip install --upgrade pip
    "$VENV_PYTHON" -m pip install -r "$PROJECT_ROOT/requirements.txt"
    ok "Dependencies installed"
else
    ok "Core dependencies are present"
fi

# ── Create required directories ─────────────────────────────────────────────
mkdir -p \
    "$PROJECT_ROOT/models" \
    "$PROJECT_ROOT/data/cache" \
    "$PROJECT_ROOT/data/embeddings/chroma" \
    "$PROJECT_ROOT/data/outputs" \
    "$PROJECT_ROOT/data/prompts" \
    "$PROJECT_ROOT/data/test_documents"
ok "Project directories ready"

# ── Source .env if present ──────────────────────────────────────────────────
if [[ -f "$PROJECT_ROOT/.env" ]]; then
    set -a
    # Strip carriage returns: a .env with Windows line endings would crash the script
    # shellcheck source=/dev/null
    source /dev/stdin <<<"$(tr -d '\r' < "$PROJECT_ROOT/.env")"
    set +a
    ok "Loaded .env"
fi

# ── Read default Ollama model from config ───────────────────────────────────
DEFAULT_MODEL=$("$VENV_PYTHON" - <<'PY'
import yaml
import sys

try:
    with open("config/model_config.yaml") as f:
        cfg = yaml.safe_load(f)
    print(cfg.get("ollama", {}).get("default_model", "qwen2.5:7b"))
except Exception:
    print("qwen2.5:7b")
PY
)
OLLAMA_HOST="${OLLAMA_HOST:-http://localhost:11434}"
info "Default Ollama model: $DEFAULT_MODEL"
info "Ollama host: $OLLAMA_HOST"

# ── Check Ollama availability ───────────────────────────────────────────────
if ! command -v ollama &>/dev/null; then
    error "Ollama is not installed. Download it from https://ollama.ai"
    exit 1
fi
ok "Ollama binary found"

ollama_is_running() {
    "$VENV_PYTHON" - <<PY >/dev/null 2>&1
import ollama, sys
try:
    ollama.Client(host="$OLLAMA_HOST").list()
    sys.exit(0)
except Exception:
    sys.exit(1)
PY
}

start_ollama() {
    info "Ollama is not responding at $OLLAMA_HOST — starting ollama serve..."
    export OLLAMA_NUM_GPU=99
    nohup ollama serve >/tmp/rag-404-ollama.log 2>&1 &

    local i
    for i in {1..10}; do
        sleep 1
        if ollama_is_running; then
            ok "Ollama is now running"
            return 0
        fi
    done

    error "Could not start Ollama. Check /tmp/rag-404-ollama.log"
    return 1
}

if ! ollama_is_running; then
    if ! start_ollama; then
        exit 1
    fi
else
    ok "Ollama is running"
fi

# ── Ensure default model is pulled ──────────────────────────────────────────
model_is_present() {
    local model="$1"
    "$VENV_PYTHON" - <<PY >/dev/null 2>&1
import ollama, sys
try:
    models = [m.model for m in ollama.Client(host="$OLLAMA_HOST").list().models]
    # Ollama lists untagged models as "<name>:latest"
    wanted = "$model" if ":" in "$model" else "$model:latest"
    sys.exit(0 if wanted in models else 1)
except Exception:
    sys.exit(1)
PY
}

if ! model_is_present "$DEFAULT_MODEL"; then
    info "Pulling Ollama model: $DEFAULT_MODEL ..."
    ollama pull "$DEFAULT_MODEL"
    ok "Model pulled: $DEFAULT_MODEL"
else
    ok "Model available: $DEFAULT_MODEL"
fi

# ── Find an available port ──────────────────────────────────────────────────
find_port() {
    if [[ -n "${STREAMLIT_PORT:-}" ]]; then
        echo "$STREAMLIT_PORT"
        return
    fi

    "$VENV_PYTHON" - <<'PY'
import socket
for port in range(8501, 8511):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("localhost", port))
            print(port)
            break
        except OSError:
            continue
PY
}

PORT=$(find_port)
if [[ -z "$PORT" ]]; then
    error "No available port found in range 8501-8510"
    exit 1
fi
ok "Available port: $PORT"

# ── Check mode: stop before launching ───────────────────────────────────────
if [[ "$CHECK_MODE" == true ]]; then
    ok "Environment check complete. Ready to launch on http://localhost:$PORT"
    exit 0
fi

# ── Launch Streamlit ────────────────────────────────────────────────────────
info "Launching RAG-404 at http://localhost:$PORT"
exec "$VENV_PYTHON" -m streamlit run "$PROJECT_ROOT/src/app/streamlit_app.py" \
    --browser.gatherUsageStats=false \
    --server.showEmailPrompt=false \
    --server.address=localhost \
    --server.port="$PORT"
