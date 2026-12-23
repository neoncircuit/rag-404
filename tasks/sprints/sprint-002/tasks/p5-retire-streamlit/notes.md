# Notes: p5-retire-streamlit

- **Hidden packages:** without Streamlit a fresh install has no `altair`, `httptools`, `narwhals`, `pydeck`, `toml` or `watchdog`. Only `httptools` matters: uvicorn falls back to `h11`. All checks ran with these packages hidden by an import hook, so the existing `.venv` did not have to change.
- **Status line:** the page looked at `ready` before `llm_reachable`. For llama.cpp, "not reachable" only means "not loaded yet", so the backend decides.
- **Removed tests:** one for the old launcher script, eight for the old page. Sources, warnings and progress are tested on the new page.
- **`python-dotenv`** is imported by `api/__main__.py` and `scripts/run_eval.py` but is not in `requirements.txt`; `mlflow` and `chromadb` bring it. Not changed here.
- **`rag-app`** (`setup.py`) now starts the web API.
