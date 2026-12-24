# Task: Keep test events out of the real logs

**Sprint:** `sprint-002`
**Created:** 2026-12-24

## Goal

Running the Python tests changes neither `data/security_audit.log` nor `data/outputs/rag_system.log`.

## Constraints & Context

- Asked for by James on 2026-12-24, after the finding in `p5-collection-guard`.
- Only test code changes. Lines already in the logs stay: made-up and real events cannot be told apart safely.

## Acceptance Criteria

- [x] `tests/test_log_isolation.py` fails before the fix and passes after it
- [x] Both logs have the same checksum before and after `check.py`, which exits 0
- [x] No temporary log folder stays behind

## Status

`done`
