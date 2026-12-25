# Task: Prepare the demo with one command

**Sprint:** `sprint-004`
**Created:** 2026-12-25

## Goal

`./run.sh --demo` starts the app and gets it ready to show: the legal sample article is in its own `demo` collection, that collection is open, the models are loaded and stay loaded, and one real question has been answered with sources. It ends with a clear "Demo ready" or a clear error.

## Constraints & Context

- The embedding model lives inside the app's process. A script that loads it by itself would warm up the wrong process, and a second process writing to the same Chroma folder is a risk. So the script prepares the **running app through its local API**.
- Changes to the backlog line: the re-ranker is not loaded separately. It is off by default and the page cannot switch it on, so the demo does not use it. If the config switches it on, the test question loads it.
- Ollama unloads a model after a few idle minutes (5 by default, 2 measured on James' computer), so an introduction before the first question would undo the warm-up. The script asks Ollama to keep the model.
- The script works on its own too, for an app that is already running (also in Docker).
- Other collections are never changed. If `demo` holds a document that is not the sample, stop and say so.
- Only `127.0.0.1`, standard library for HTTP, no new dependency (rules 1, 11). Both backends (rule 3).
- No change to how answers are found or written.
- James asked for this task on 2026-12-25 at 15:30, before his 16:00 limit for code changes.

## Acceptance Criteria

- [x] On an empty store, the script creates `demo`, opens it, adds the sample article and gets an answer with sources
- [x] A second run leaves one copy of the article, and other collections keep their documents
- [x] If `demo` holds another document, nothing is added, the earlier collection is open again and the exit code is 1
- [x] Clear error and exit code 1 for: missing sample file, app not reachable, Ollama not answering, app busy, refused answer, answer without sources, failed answer
- [x] With Ollama, the model stays loaded for 3 hours, also after later questions; with llama.cpp this step is skipped
- [x] `./run.sh --demo` does all of it from a stopped app, and Ctrl+C stops everything; `./run.sh`, `--dev` and `--check` work as before
- [x] Real run with `qwen2.5:7b` on a temporary store: time of the first question with and without preparing is measured
- [x] `make check` and `pnpm e2e` pass; AGENTS.md, README and the setup guide name the command (rule 16)

## Plan

1. Failing tests against the real API on a free local port, with a fake pipeline.
2. `OllamaClient.keep_loaded()` and `scripts/prepare_demo.py`.
3. `--demo` in `run.sh`, `make demo`.
4. Real runs on a temporary store, docs, review.

## Status

`done`

## Outcome

`./run.sh --demo` ends with "Demo ready" or "Demo NOT ready" and the reason. In the real trial the next question took 2.8 s, without preparing 14.0 s.
