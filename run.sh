#!/usr/bin/env bash
# RAG-404 launcher: validates/repairs the environment and starts the app.
#
# Usage:
#   ./run.sh              # build the page if changed and serve it on 127.0.0.1:8404
#   ./run.sh --dev        # API on 8404 and live page on http://127.0.0.1:8405
#   ./run.sh --streamlit  # the Streamlit app
#   ./run.sh --check      # validate/repair only, do not launch

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
BACKEND_ROOT="$PROJECT_ROOT/apps/backend-py"
FRONTEND_ROOT="$PROJECT_ROOT/apps/frontend-ts"
cd "$PROJECT_ROOT"

MODE="web"
case "${1:-}" in
    "") ;;
    --check) MODE="check" ;;
    --dev) MODE="dev" ;;
    --streamlit) MODE="streamlit" ;;
    -h|--help)
        cat <<'TEXT'
Usage: ./run.sh [--dev | --streamlit | --check]

  (no option)  Build the page if changed and serve the web app on http://127.0.0.1:8404
  --dev        Start the API on 8404 and the live page on http://127.0.0.1:8405
  --streamlit  Start the Streamlit app
  --check      Repair and check the environment only, without starting a server
TEXT
        exit 0 ;;
    *)
        echo "Unknown option: $1" >&2
        echo "Usage: ./run.sh [--dev | --streamlit | --check]" >&2
        exit 2 ;;
esac
if [[ $# -gt 1 ]]; then
    echo "Too many arguments." >&2
    echo "Usage: ./run.sh [--dev | --streamlit | --check]" >&2
    exit 2
fi

info() { echo -e "\033[96m[INFO]\033[0m $1"; }
ok() { echo -e "\033[92m[OK]\033[0m $1"; }
warn() { echo -e "\033[93m[WARN]\033[0m $1"; }
error() { echo -e "\033[91m[ERROR]\033[0m $1" >&2; }

# ── Find Python 3.10+ ───────────────────────────────────────────────────────
PYTHON=""
for py in python3.12 python3.11 python3.10 python3 python; do
    if command -v "$py" &>/dev/null; then
        version=$("$py" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || true)
        if [[ -n "$version" ]]; then
            major=${version%%.*}; minor=${version#*.}
            if [[ "$major" -ge 3 && "$minor" -ge 10 ]]; then PYTHON="$py"; break; fi
        fi
    fi
done
if [[ -z "$PYTHON" ]]; then error "Python 3.10+ is required. Install it first."; exit 1; fi
ok "Using $PYTHON ($($PYTHON --version))"

VENV_DIR="$BACKEND_ROOT/.venv"
VENV_PYTHON="$VENV_DIR/bin/python"

# ── Ensure a working virtual environment exists ─────────────────────────────
venv_works() { "$VENV_PYTHON" -c 'import sys; sys.exit(sys.version_info < (3, 10))' &>/dev/null; }
if [[ -e "$VENV_DIR" ]] && ! venv_works; then
    BROKEN_DIR="$VENV_DIR.broken-$(date +%Y%m%d-%H%M%S)"
    warn "The virtual environment does not work. Moving it to $BROKEN_DIR (delete it once the app runs)"
    mv "$VENV_DIR" "$BROKEN_DIR"
fi
if [[ ! -e "$VENV_DIR" ]]; then
    info "Creating a virtual environment at $VENV_DIR..."
    "$PYTHON" -m venv "$VENV_DIR"
    ok "Virtual environment created"
else
    ok "Virtual environment works"
fi
if ! "$VENV_PYTHON" -m pip --version &>/dev/null; then
    warn "pip does not work. Restoring it..."
    "$VENV_PYTHON" -m ensurepip --upgrade || warn "Could not restore pip, so nothing can be repaired"
fi

# ── Install everything into a new environment, repair a damaged one ─────────
if ! "$VENV_PYTHON" -m pip show --quiet streamlit &>/dev/null; then
    info "Installing dependencies from requirements.txt (this can take several minutes)..."
    "$VENV_PYTHON" -m pip install -r "$BACKEND_ROOT/requirements.txt" \
        || warn "Some packages did not install. Checking whether the app can run without them..."
fi
info "Checking dependencies..."
if ! (cd "$BACKEND_ROOT" && "$VENV_PYTHON" scripts/repair_deps.py); then exit 1; fi
ok "Dependencies work"

# ── Create required directories ─────────────────────────────────────────────
mkdir -p "$PROJECT_ROOT/models" "$PROJECT_ROOT/data/cache" "$PROJECT_ROOT/data/embeddings/chroma" \
    "$PROJECT_ROOT/data/outputs" "$PROJECT_ROOT/data/prompts" "$PROJECT_ROOT/data/test_documents"
ok "Project directories ready"

# ── Source .env if present ──────────────────────────────────────────────────
CALLER_WEB_PORT="${WEB_PORT:-}"
if [[ -f "$PROJECT_ROOT/.env" ]]; then
    set -a
    # Strip carriage returns: a .env with Windows line endings would crash the script
    # shellcheck source=/dev/null
    source /dev/stdin <<<"$(tr -d '\r' < "$PROJECT_ROOT/.env")"
    set +a
    ok "Loaded .env"
fi
# A port given on the command line wins over .env
WEB_PORT="${CALLER_WEB_PORT:-${WEB_PORT:-8404}}"

# ── Read default Ollama model from config ───────────────────────────────────
DEFAULT_MODEL=$("$VENV_PYTHON" - <<'PY'
import yaml

try:
    with open("apps/backend-py/config/model_config.yaml") as f:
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
        if ollama_is_running; then ok "Ollama is now running"; return 0; fi
    done
    error "Could not start Ollama. Check /tmp/rag-404-ollama.log"
    return 1
}
if ! ollama_is_running; then
    if ! start_ollama; then exit 1; fi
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

# ── Streamlit keeps its port search ─────────────────────────────────────────
find_streamlit_port() {
    if [[ -n "${STREAMLIT_PORT:-}" ]]; then echo "$STREAMLIT_PORT"; return; fi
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

if [[ "$MODE" == "streamlit" ]]; then
    PORT=$(find_streamlit_port)
    if [[ -z "$PORT" ]]; then error "No available port found in range 8501-8510"; exit 1; fi
    ok "Available port: $PORT"
    info "Launching Streamlit at http://localhost:$PORT"
    cd "$BACKEND_ROOT"
    exec "$VENV_PYTHON" -m streamlit run "src/app/streamlit_app.py" \
        --browser.gatherUsageStats=false --server.showEmailPrompt=false \
        --server.address=localhost --server.port="$PORT"
fi

# ── Web modes: validate WEB_PORT, then check ports/frontend and launch ──────
if ! [[ "$WEB_PORT" =~ ^[0-9]+$ ]] || (( 10#$WEB_PORT < 1 || 10#$WEB_PORT > 65535 )); then
    error "WEB_PORT must be a whole number between 1 and 65535."
    exit 1
fi
WEB_PORT=$((10#$WEB_PORT))
export WEB_PORT

if ! VENV_PYTHON="$VENV_PYTHON" bash "$FRONTEND_ROOT/scripts/frontend-env.sh" "$MODE" "$WEB_PORT"; then
    exit 1
fi

if [[ "$MODE" == "check" ]]; then
    ok "Environment check complete. Ready to launch on http://127.0.0.1:$WEB_PORT"
    exit 0
fi

if [[ "$MODE" == "dev" ]]; then
    LIVE_PORT=$((WEB_PORT + 1))
    info "Launching API on http://127.0.0.1:$WEB_PORT and live page on http://127.0.0.1:$LIVE_PORT"
    exec node "$FRONTEND_ROOT/scripts/dev.mjs" "$VENV_PYTHON" "$BACKEND_ROOT" "$WEB_PORT"
fi

info "Launching the web app at http://127.0.0.1:$WEB_PORT"
cd "$BACKEND_ROOT"
exec "$VENV_PYTHON" -m api
