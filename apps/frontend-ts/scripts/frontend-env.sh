#!/usr/bin/env bash
# Checks web ports, repairs frontend packages and builds the page when needed.
# Usage: frontend-env.sh <web|dev|check> <web-port> (VENV_PYTHON must be set)

set -euo pipefail

MODE="$1"
WEB_PORT="$2"
FRONTEND_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

info() { echo -e "\033[96m[INFO]\033[0m $1"; }
ok() { echo -e "\033[92m[OK]\033[0m $1"; }
warn() { echo -e "\033[93m[WARN]\033[0m $1"; }
error() { echo -e "\033[91m[ERROR]\033[0m $1" >&2; }

port_in_use() {
    "$VENV_PYTHON" - "$1" <<'PY'
import socket, sys
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind(("127.0.0.1", int(sys.argv[1])))
    except OSError:
        sys.exit(0)
sys.exit(1)
PY
}

check_port() {
    local port="$1" label="$2"
    if port_in_use "$port"; then
        error "Port $port is already in use ($label). Set WEB_PORT to a free port or stop the server on $port."
        exit 1
    fi
}

if [[ "$MODE" == "web" ]]; then
    check_port "$WEB_PORT" "WEB_PORT"
elif [[ "$MODE" == "dev" ]]; then
    if (( WEB_PORT >= 65535 )); then
        error "WEB_PORT must be below 65535 for --dev (the live page uses WEB_PORT + 1)."
        exit 1
    fi
    check_port "$WEB_PORT" "API, WEB_PORT"
    check_port "$((WEB_PORT + 1))" "live page, WEB_PORT + 1"
fi

if ! command -v node >/dev/null 2>&1 || ! command -v pnpm >/dev/null 2>&1; then
    if [[ "$MODE" == "dev" ]]; then
        error "--dev needs Node 24 and pnpm. Install both first."
        exit 1
    elif [[ -f "$FRONTEND_ROOT/out/index.html" ]]; then
        warn "Node or pnpm is missing. Serving the existing built page; install Node 24 and pnpm to rebuild it."
    else
        error "The web page is not built and Node 24 or pnpm is missing. Install Node 24 and pnpm, then run ./run.sh again."
        exit 1
    fi
else
    info "Checking frontend packages..."
    if ! (cd "$FRONTEND_ROOT" && node scripts/frontend.mjs ensure); then
        error "Frontend packages could not be repaired."
        exit 1
    fi
    ok "Frontend packages work"
    if [[ "$MODE" == "web" ]]; then
        info "Checking frontend build..."
        if ! (cd "$FRONTEND_ROOT" && node scripts/frontend.mjs build-if-needed); then
            error "Frontend build failed."
            exit 1
        fi
        ok "Frontend build ready"
    fi
fi
