# Handoff: One shared search step for both answer paths

- New: `src/rag/passage_search.py` (`PassageSearch`, `SearchSwitches`) and its tests. `pipeline.py`: 726 to 670 lines.
- No setting, reply or MLflow name changed. No new dependency.
- Check: `make check`. The recording is described in `notes.md`; its script was temporary.
- Not run: llama.cpp (no model file here), the browser tests (the page did not change).
