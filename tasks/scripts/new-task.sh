#!/usr/bin/env bash
#
# Scaffold an active task from active/_template and register it in the current sprint.
#
#   new-task.sh <task-slug> [--title "Human Readable Title"] [--force]
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TASKS_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

ACTIVE_DIR="$TASKS_DIR/active"
TEMPLATE_DIR="$ACTIVE_DIR/_template"
SPRINT_FILE="$TASKS_DIR/current_sprint.md"

usage() {
  cat <<'EOF'
Usage: new-task.sh <task-slug> [options]

  <task-slug>   kebab-case folder name, e.g. fix-pagination-bug
  --title       Title written into task.md (default: derived from the slug)
  --force       Create the folder even when no sprint is ACTIVE. Skips registration.

Creates tasks/active/<task-slug>/{task.md,notes.md} and adds a checklist entry to
the "Sprint Tasks" section of tasks/current_sprint.md.
EOF
}

escape_sed() {
  printf '%s' "$1" | sed -e 's/[&|\\]/\\&/g'
}

sprint_field() {
  grep -m1 "^\\*\\*$1:\\*\\*" "$SPRINT_FILE" 2>/dev/null \
    | sed -E 's/.*`([^`]+)`.*/\1/' || true
}

main() {
  local slug="${1:-}"
  if [ -z "$slug" ] || [ "$slug" = "-h" ] || [ "$slug" = "--help" ]; then
    usage
    if [ -z "$slug" ]; then
      exit 1
    fi
    exit 0
  fi
  shift

  local title="" force=0
  while [ $# -gt 0 ]; do
    case "$1" in
      --title)
        if [ $# -lt 2 ]; then
          echo "error: --title requires a value" >&2
          exit 1
        fi
        title="$2"
        shift 2
        ;;
      --force)
        force=1
        shift
        ;;
      *)
        echo "error: unknown option '$1'" >&2
        usage >&2
        exit 1
        ;;
    esac
  done

  if ! printf '%s' "$slug" | grep -Eq '^[a-z0-9]+(-[a-z0-9]+)*$'; then
    echo "error: slug must be kebab-case (a-z, 0-9, single dashes): '$slug'" >&2
    exit 1
  fi

  local status sprint
  status="$(sprint_field Status)"
  sprint="$(sprint_field Sprint)"

  if [ "$status" != "ACTIVE" ] && [ "$force" -ne 1 ]; then
    echo "error: no ACTIVE sprint (current status: '${status:-unknown}')." >&2
    echo "       open one:        tasks/scripts/new-sprint.sh open" >&2
    echo "       or use backlog:  add it to tasks/todo.md" >&2
    exit 1
  fi

  local dest="$ACTIVE_DIR/$slug"
  if [ -e "$dest" ]; then
    echo "error: tasks/active/$slug already exists." >&2
    exit 1
  fi

  if [ -z "$title" ]; then
    title="$(printf '%s' "$slug" | tr '-' ' ' | awk '{ print toupper(substr($0, 1, 1)) substr($0, 2) }')"
  fi

  local safe_title today
  safe_title="$(escape_sed "$title")"
  today="$(date +%F)"

  mkdir -p "$dest"
  sed -e "s|<Short Descriptive Name>|$safe_title|" \
      -e "s|sprint-NNN|$sprint|g" \
      -e "s|<YYYY-MM-DD>|$today|g" \
      "$TEMPLATE_DIR/task.md" > "$dest/task.md"
  cp "$TEMPLATE_DIR/notes.md" "$dest/notes.md"

  local registered="no"
  if [ "$status" = "ACTIVE" ]; then
    local entry="- [ ] $title (\`active/$slug/\`)"
    local tmp="$SPRINT_FILE.tmp.$$"

    awk -v entry="$entry" '
      function flush(   i, last) {
        last = -1
        for (i = 0; i < n; i++) {
          if (body[i] !~ /^[[:space:]]*$/) last = i
        }
        for (i = 0; i <= last; i++) {
          if (body[i] ~ /^- \[ \] <Task name>/) continue
          print body[i]
        }
        print entry
        n = 0
      }

      BEGIN { in_section = 0; n = 0 }
      /^## Sprint Tasks/ { in_section = 1; print; next }
      in_section && /^## / {
        flush()
        print ""
        in_section = 0
      }
      in_section { body[n++] = $0; next }
      { print }
      END { if (in_section) flush() }
    ' "$SPRINT_FILE" > "$tmp"

    mv "$tmp" "$SPRINT_FILE"
    registered="yes"
  fi

  echo "created tasks/active/$slug/"
  if [ "$registered" = "yes" ]; then
    echo "  registered in tasks/current_sprint.md under $sprint"
  else
    echo "  not registered (no ACTIVE sprint) — add it manually before working on it"
  fi
  echo
  echo "Next: fill in Goal and Acceptance Criteria in tasks/active/$slug/task.md."
}

main "$@"
