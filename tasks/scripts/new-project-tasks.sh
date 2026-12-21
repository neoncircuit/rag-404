#!/usr/bin/env bash
#
# Install this tasks/ system into an existing project that was not started from the template.
#
#   new-project-tasks.sh <target-dir> [--force]
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TASKS_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

usage() {
  cat <<'EOF'
Usage: new-project-tasks.sh <target-dir> [--force]

Copies the tasks system — contract, live files, templates, and scripts — into
<target-dir>/tasks/, with no task history attached.

  --force   If <target-dir>/tasks already exists, move it aside to
            tasks.bak.<timestamp> before installing.
EOF
}

main() {
  local target="" force=0 arg
  for arg in "$@"; do
    case "$arg" in
      --force) force=1 ;;
      -h | --help)
        usage
        exit 0
        ;;
      -*)
        echo "error: unknown option '$arg'" >&2
        usage >&2
        exit 1
        ;;
      *)
        if [ -n "$target" ]; then
          echo "error: unexpected argument '$arg'" >&2
          exit 1
        fi
        target="$arg"
        ;;
    esac
  done

  if [ -z "$target" ]; then
    usage >&2
    exit 1
  fi

  mkdir -p "$target"
  target="$(cd "$target" && pwd)"
  local dest="$target/tasks"

  if [ -e "$dest" ]; then
    if [ "$force" -ne 1 ]; then
      echo "error: $dest already exists." >&2
      echo "       use --force to move it aside and reinstall." >&2
      exit 1
    fi
    local backup="$dest.bak.$(date +%Y%m%d%H%M%S)"
    mv "$dest" "$backup"
    echo "moved existing tasks/ to ${backup#"$target"/}"
  fi

  mkdir -p "$dest/active" "$dest/sprints" "$dest/done" "$dest/scripts"

  cp "$TASKS_DIR/index.md" "$dest/index.md"
  cp "$TASKS_DIR/current_sprint.md" "$dest/current_sprint.md"
  cp "$TASKS_DIR/todo.md" "$dest/todo.md"
  cp -R "$TASKS_DIR/active/_template" "$dest/active/_template"
  cp -R "$TASKS_DIR/sprints/_template" "$dest/sprints/_template"
  cp "$TASKS_DIR/done/README.md" "$dest/done/README.md"
  cp "$TASKS_DIR"/scripts/*.sh "$dest/scripts/"
  chmod +x "$dest"/scripts/*.sh

  echo "installed the tasks system at ${dest#"$target"/}/"
  echo
  echo "Next:"
  echo "  tasks/scripts/new-sprint.sh open"
}

main "$@"
