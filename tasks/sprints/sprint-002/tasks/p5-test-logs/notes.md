# Notes: p5-test-logs

- `src/utils/logger.py` opens the log file at the first import that asks for a logger, so its folder is changed in `pytest_configure`, before the test modules are read.
- The audit path is redirected only when it lies in the repo, so `test_project_paths.py` still checks the real default.
