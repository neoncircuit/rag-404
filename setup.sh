#!/usr/bin/env bash
# RAG-404 Quick Setup (Linux / macOS / WSL)
# Usage: chmod +x setup.sh && ./setup.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Find Python 3.10+
for py in python3.12 python3.11 python3.10 python3 python; do
    if command -v "$py" &>/dev/null; then
        version=$("$py" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>/dev/null)
        major=$(echo "$version" | cut -d. -f1)
        minor=$(echo "$version" | cut -d. -f2)
        if [ "$major" -ge 3 ] && [ "$minor" -ge 10 ]; then
            PYTHON="$py"
            break
        fi
    fi
done

if [ -z "$PYTHON" ]; then
    echo "Error: Python 3.10+ not found. Install it first."
    exit 1
fi

echo "Using $PYTHON ($($PYTHON --version))"
exec "$PYTHON" "$SCRIPT_DIR/apps/backend-py/scripts/setup.py" --full "$@"
