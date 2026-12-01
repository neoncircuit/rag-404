#!/usr/bin/env bash
#
# Open or close a sprint.
#
#   new-sprint.sh open  [--force]   Create sprints/sprint-NNN/ and a fresh current_sprint.md
#   new-sprint.sh close [--force]   Archive active task folders into the current sprint, reset to IDLE
#
# Operates relative to the tasks/ directory, wherever it is invoked from.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TASKS_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

SPRINT_FILE="$TASKS_DIR/current_sprint.md"
SPRINTS_DIR="$TASKS_DIR/sprints"
ACTIVE_DIR="$TASKS_DIR/active"
TEMPLATE_DIR="$SPRINTS_DIR/_template"

usage() {
  cat <<'EOF'
Usage: new-sprint.sh <open|close> [--force]

  open    Create sprints/sprint-NNN/tasks/ from the template and write a fresh
          current_sprint.md for it, marked ACTIVE.
  close   Snapshot current_sprint.md into the sprint folder, move every active
          task folder into sprints/sprint-NNN/tasks/, and reset current_sprint.md
          to IDLE.

  --force   open: start a new sprint while one is still ACTIVE.
            close: archive even when the sprint is already IDLE.
EOF
}

sprint_id() {
  grep -m1 '^\*\*Sprint:\*\*' "$SPRINT_FILE" 2>/dev/null \
    | sed -E 's/.*`([^`]+)`.*/\1/' || true
}

sprint_status() {
  grep -m1 '^\*\*Status:\*\*' "$SPRINT_FILE" 2>/dev/null \
    | sed -E 's/.*`([^`]+)`.*/\1/' || true
}

is_number() {
  case "${1:-}" in
    '' | *[!0-9]*) return 1 ;;
    *) return 0 ;;
  esac
}

max_sprint_number() {
  local max=0 dir num
  shopt -s nullglob
  for dir in "$SPRINTS_DIR"/sprint-*; do
    num="${dir##*-}"
    is_number "$num" || continue
    if [ "$((10#$num))" -gt "$max" ]; then
      max=$((10#$num))
    fi
  done
  printf '%s' "$max"
}

render_sprint_file() {
  local template="$1" dest="$2" id="$3"
  if [ -f "$dest" ]; then
    return 0
  fi
  sed -e "s|sprint-NNN|$id|g" "$template" > "$dest"
}

cmd_open() {
  local force=0
  if [ "${1:-}" = "--force" ]; then
    force=1
  fi

  local status current
  status="$(sprint_status)"
  current="$(sprint_id)"

  if [ "$status" = "ACTIVE" ] && [ "$force" -ne 1 ]; then
    echo "error: $current is still ACTIVE." >&2
    echo "       close it first:   tasks/scripts/new-sprint.sh close" >&2
    echo "       or force it:      tasks/scripts/new-sprint.sh open --force" >&2
    exit 1
  fi

  local max next id dir today
  max="$(max_sprint_number)"
  if is_number "${current##*-}"; then
    if [ "$((10#${current##*-}))" -gt "$max" ]; then
      max="$((10#${current##*-}))"
    fi
  fi
  next=$((max + 1))
  id="$(printf 'sprint-%03d' "$next")"
  dir="$SPRINTS_DIR/$id"
  today="$(date +%F)"

  mkdir -p "$dir/tasks"
  render_sprint_file "$TEMPLATE_DIR/sprint.md" "$dir/sprint.md" "$id"
  render_sprint_file "$TEMPLATE_DIR/completed.md" "$dir/completed.md" "$id"

  sed -e "s|sprint-NNN|$id|g" -e 's|`IDLE`|`ACTIVE`|' "$TEMPLATE_DIR/current_sprint.md" \
    | awk -v today="$today" '
        !done && /<YYYY-MM-DD>/ { sub(/<YYYY-MM-DD>/, today); done = 1 }
        { print }
      ' > "$SPRINT_FILE"

  echo "opened $id"
  echo "  record: ${dir#"$TASKS_DIR"/}/"
  echo "  scope:  tasks/current_sprint.md"
  echo
  echo "Next: fill in Goal, Dates, and Sprint Tasks in tasks/current_sprint.md."
}

cmd_close() {
  local force=0
  if [ "${1:-}" = "--force" ]; then
    force=1
  fi

  local id status
  id="$(sprint_id)"
  status="$(sprint_status)"

  if ! is_number "${id##*-}"; then
    echo "error: current_sprint.md does not name a sprint (found: '${id}')." >&2
    echo "       open one first:   tasks/scripts/new-sprint.sh open" >&2
    exit 1
  fi

  if [ "$status" = "IDLE" ] && [ "$force" -ne 1 ]; then
    echo "error: $id is IDLE — nothing to close." >&2
    echo "       use --force to archive anyway." >&2
    exit 1
  fi

  local dir
  dir="$SPRINTS_DIR/$id"
  mkdir -p "$dir/tasks"
  render_sprint_file "$TEMPLATE_DIR/sprint.md" "$dir/sprint.md" "$id"
  render_sprint_file "$TEMPLATE_DIR/completed.md" "$dir/completed.md" "$id"

  if [ -f "$dir/sprint-snapshot.md" ]; then
    echo "note: ${dir#"$TASKS_DIR"/}/sprint-snapshot.md already exists, keeping the original." >&2
  else
    cp "$SPRINT_FILE" "$dir/sprint-snapshot.md"
  fi

  local moved=0 entry name
  shopt -s nullglob
  for entry in "$ACTIVE_DIR"/*/; do
    name="$(basename "$entry")"
    if [ "$name" = "_template" ]; then
      continue
    fi
    if [ -e "$dir/tasks/$name" ]; then
      echo "warn: $name already exists in $id, leaving it in active/" >&2
      continue
    fi
    mv "$entry" "$dir/tasks/$name"
    moved=$((moved + 1))
  done

  cp "$TEMPLATE_DIR/current_sprint.md" "$SPRINT_FILE"

  echo "closed $id ($moved task folder(s) archived)"
  echo "  record: ${dir#"$TASKS_DIR"/}/"
  echo "  status: IDLE — current_sprint.md reset"
  echo
  echo "Next: complete ${dir#"$TASKS_DIR"/}/sprint.md — results, lessons, velocity."
}

main() {
  local action="${1:-}"
  if [ -z "$action" ] || [ "$action" = "-h" ] || [ "$action" = "--help" ]; then
    usage
    if [ -z "$action" ]; then
      exit 1
    fi
    exit 0
  fi

  shift
  case "$action" in
    open) cmd_open "$@" ;;
    close) cmd_close "$@" ;;
    *)
      echo "error: unknown action '$action'" >&2
      usage >&2
      exit 1
      ;;
  esac
}

main "$@"
