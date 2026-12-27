# Handoff: Tell articles from judgments

- One sentence added to `document_type` in `config/prompt_templates.yaml`.
- Eight made-up documents (six articles, two judgments) and their labels; `--allow-unverified` in `scripts/eval_document_types.py`.
- Result: 30 of 30, before 28 of 30. Limits in `docs/evaluation.md`.
- Check: `make check`; `python scripts/eval_document_types.py` with Ollama.
- Not run: llama.cpp, the page (nothing changed there).
