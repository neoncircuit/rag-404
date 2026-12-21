# Handoff

## What changed

| File | Change |
| --- | --- |
| `src/rag/output_validator.py` | Added named text-stop-word/prefix/word-regex constants and `_text_keywords()`; updated `_check_topic_divergence()` to tokenize punctuation, normalize apostrophes, preserve hyphen/apostrophe inner characters, drop possessive suffixes, and match keywords by the first four letters. |
| `tests/test_output_validator.py` | Added acceptance tests through `validate_response()` and private topic checks, including straight/curly apostrophe, off-topic answers, short/stop-only questions, prefix matching, and the `Who died?` limit. Existing tests were not modified. |

## How to verify

```text
source .venv/bin/activate && python -m pytest tests/test_output_validator.py -q
# 26 passed in 2.08s
```

```text
source .venv/bin/activate && python scripts/check.py
# 191 files already formatted
# All checks passed!
# 522 passed, 14 deselected in 37.71s
# All 3 checks passed; exit 0
```

```text
git diff HEAD --name-only | grep -v '^tasks/'
# src/rag/output_validator.py
# tests/test_output_validator.py
```

```text
python3 - <<'PY'
import ast
from pathlib import Path
p=Path('src/rag/output_validator.py')
tree=ast.parse(p.read_text())
for node in ast.walk(tree):
    if isinstance(node, ast.FunctionDef) and node.name in {'_text_keywords','_check_topic_divergence'}:
        print(node.name, node.end_lineno-node.lineno+1)
PY
# _text_keywords 18
# _check_topic_divergence 31
```

## Acceptance criteria

- [x] `validate_response()` passes for plaintiff and ruling questions (straight/curly apostrophe) and appealed question — added `test_ordinary_short_questions_pass`, scoped tests pass.
- [x] Each of those three questions flags both off-topic answers — `test_off_topic_answers_flagged_for_short_questions` passed.
- [x] `Who died?` remains a known limit — private test `test_who_died_limit_is_preserved` expects 1.0.
- [x] Short/stop-only questions and empty question/answer return 0 — private tests passed, with empty cases retained from existing tests.
- [x] Existing tests pass unchanged — scoped test run reports 26 passing tests and the full suite passes 522 tests.
- [x] Both changed functions are under 50 lines — `_text_keywords`: 18; `_check_topic_divergence`: 31.
- [x] `python scripts/check.py` exits 0 — format/lint/unit all pass.

## Not run

- No network or Ollama tests were run; the scoped tests and full unit suite use local fakes/config mocks.
- No commit, push, task-folder move, or sprint-list update was performed.

## Deviations from task.md

- None.

## Open questions

- None.
