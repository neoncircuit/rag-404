# Handoff: p5-test-logs

## What changed

- `tests/conftest.py`: security events and the app log go to temporary folders during a test run.
- `tests/test_log_isolation.py`: fails if a test could reach the real logs.

## Verified

- Both new tests failed first. That run added one made-up line to the real audit log, the last one.
- `check.py` exits 0 (784 passed); both logs had the same checksum before and after; no temporary folder left.

## Not run

- Integration tests with a live Ollama; they use the same `conftest.py`.
- Scripts that tests start as separate processes are not redirected. The checksums show that none writes to the logs now.
