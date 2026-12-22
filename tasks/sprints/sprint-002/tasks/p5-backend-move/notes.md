# Scratchpad & Notes

Disposable working memory for this task. Anything permanent belongs in
`task.md`, `docs/`, or the sprint retrospective — not here.

## Observations

### Before move: baseline

Recorded before any `git mv` or folder move.

- `PATH="$PWD/.venv/bin:$PATH" python scripts/check.py`
  - Format check: passed.
  - Ruff lint: passed.
  - Unit tests: 627 passed, 14 deselected; 0 failed.
  - Overall: all 3 checks passed.
  - Runtime: pytest 9.2.0 under `.venv/bin/python` (Python 3.10.12).
- The first baseline invocation without the venv on `PATH` could not find `pytest`; it was retried with `.venv/bin` on `PATH` and passed.
- `find data models -type f | sort` output begins below.

## Attempted Approaches

What was tried, and why it did or did not work. Prevents repeating dead ends.

- Before implementation, the baseline passed with 627 unit tests and 14 integration tests deselected.
- Added `test_project_paths.py` before `resolve_path`; it initially failed at import with `cannot import name resolve_path`, then passed 2 tests after the helper was added.
- Moved all Python project folders and API package with `git mv`; only intended files below `R100` remain modified in scope.
- Docker context initially included both virtualenvs; corrected `.dockerignore` to `**/.venv` and restarted the build with a small context.
- Docker build completed successfully. A temporary container became healthy and `import src.app.streamlit_app` worked from `/app/apps/backend-py`; both container and image were removed.

## Blockers / Questions

-

## References

Links, file paths, and commands worth keeping.

-

```text
data/embeddings/chroma/chroma.sqlite3
data/eval/legal_golden.jsonl
data/outputs/eval/20261221-1442_legal.json
data/outputs/eval/20261221-1640_legal.json
data/outputs/eval/20261221-1647_legal.json
data/outputs/eval/20261221-1655_legal.json
data/outputs/rag_system.log
data/samples/1487-1994-sjls-jul-171.pdf
data/samples/1487-1994-sjls-jul-171.pdf:Zone.Identifier
data/security_audit.log
data/test_documents/README.md
models/embeddings/.locks/.huggingface-shared-blobs.lock
models/embeddings/.locks/models--sentence-transformers--all-MiniLM-L6-v2/44af2e3b0fa3a0b6239e48422972bf755f28fde0.lock
models/embeddings/.locks/models--sentence-transformers--all-MiniLM-L6-v2/53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db.lock
models/embeddings/.locks/models--sentence-transformers--all-MiniLM-L6-v2/59d594003bf59880a884c574bf88ef7555bb0202.lock
models/embeddings/.locks/models--sentence-transformers--all-MiniLM-L6-v2/72b987fd805cfa2b58c4c8c952b274a11bfd5a00.lock
models/embeddings/.locks/models--sentence-transformers--all-MiniLM-L6-v2/952a9b81c0bfd99800fabf352f69c7ccd46c5e43.lock
models/embeddings/.locks/models--sentence-transformers--all-MiniLM-L6-v2/c79f2b6a0cea6f4b564fed1938984bace9d30ff0.lock
models/embeddings/.locks/models--sentence-transformers--all-MiniLM-L6-v2/cb202bfe2e3c98645018a6d12f182a434c9d3e02.lock
models/embeddings/.locks/models--sentence-transformers--all-MiniLM-L6-v2/d1514c3162bbe87b343f565fadc62e6c06f04f03.lock
models/embeddings/.locks/models--sentence-transformers--all-MiniLM-L6-v2/e7b0375001f109a6b8873d756ad4f7bbb15fbaa5.lock
models/embeddings/.locks/models--sentence-transformers--all-MiniLM-L6-v2/fb140275c155a9c7c5a3b3e0e77a9e839594a938.lock
models/embeddings/.locks/models--sentence-transformers--all-MiniLM-L6-v2/fd1b291129c607e5d49799f87cb219b27f98acdf.lock
models/embeddings/CACHEDIR.TAG
models/embeddings/blobs/.huggingface-shared-blobs
models/embeddings/blobs/78/789fdf16a3e59f4fbfb6002967ecee539a198dadb5be74ca549aa7dc9b1b55fb
models/embeddings/blobs/78/789fdf16a3e59f4fbfb6002967ecee539a198dadb5be74ca549aa7dc9b1b55fb.lock
models/embeddings/blobs/78/789fdf16a3e59f4fbfb6002967ecee539a198dadb5be74ca549aa7dc9b1b55fb.refs
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/.no_exist/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/2_Normalize/config.json
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/.no_exist/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/adapter_config.json
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/.no_exist/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/added_tokens.json
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/.no_exist/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/chat_template.jinja
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/.no_exist/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/preprocessor_config.json
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/.no_exist/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/processor_config.json
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/.no_exist/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/video_preprocessor_config.json
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/blobs/44af2e3b0fa3a0b6239e48422972bf755f28fde0
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/blobs/59d594003bf59880a884c574bf88ef7555bb0202
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/blobs/72b987fd805cfa2b58c4c8c952b274a11bfd5a00
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/blobs/952a9b81c0bfd99800fabf352f69c7ccd46c5e43
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/blobs/c79f2b6a0cea6f4b564fed1938984bace9d30ff0
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/blobs/cb202bfe2e3c98645018a6d12f182a434c9d3e02
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/blobs/d1514c3162bbe87b343f565fadc62e6c06f04f03
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/blobs/e7b0375001f109a6b8873d756ad4f7bbb15fbaa5
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/blobs/fb140275c155a9c7c5a3b3e0e77a9e839594a938
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/blobs/fd1b291129c607e5d49799f87cb219b27f98acdf
models/embeddings/models--sentence-transformers--all-MiniLM-L6-v2/refs/main
models/reranker/.locks/.huggingface-shared-blobs.lock
models/reranker/.locks/models--cross-encoder--ms-marco-MiniLM-L-6-v2/688882a79f44442ddc1f60d70334a7ff5df0fb47.lock
models/reranker/.locks/models--cross-encoder--ms-marco-MiniLM-L-6-v2/7520992f25914d962f0e2fd0e0566fc33d19ec59.lock
models/reranker/.locks/models--cross-encoder--ms-marco-MiniLM-L-6-v2/821d1aa69520101d6e0737f78a042ae25b19e5cb9160701909d10434f4aeb0ae.lock
models/reranker/.locks/models--cross-encoder--ms-marco-MiniLM-L-6-v2/88bc4f74b33a2073abc9a66cb532b889448ac3ed.lock
models/reranker/.locks/models--cross-encoder--ms-marco-MiniLM-L-6-v2/a2435fedfac32b9ad70f052d4f84007730cd3109.lock
models/reranker/.locks/models--cross-encoder--ms-marco-MiniLM-L-6-v2/fb140275c155a9c7c5a3b3e0e77a9e839594a938.lock
models/reranker/CACHEDIR.TAG
models/reranker/blobs/.huggingface-shared-blobs
models/reranker/blobs/ec/ec47d50126802f4896a3e306aab576db95489624b4e958db790be72fb7ac170c
models/reranker/blobs/ec/ec47d50126802f4896a3e306aab576db95489624b4e958db790be72fb7ac170c.lock
models/reranker/blobs/ec/ec47d50126802f4896a3e306aab576db95489624b4e958db790be72fb7ac170c.refs
models/reranker/models--cross-encoder--ms-marco-MiniLM-L-6-v2/.no_exist/233902d25c440f23af6f7d6e94d2946bac0bee0a/adapter_config.json
models/reranker/models--cross-encoder--ms-marco-MiniLM-L-6-v2/.no_exist/233902d25c440f23af6f7d6e94d2946bac0bee0a/added_tokens.json
models/reranker/models--cross-encoder--ms-marco-MiniLM-L-6-v2/.no_exist/233902d25c440f23af6f7d6e94d2946bac0bee0a/chat_template.jinja
models/reranker/models--cross-encoder--ms-marco-MiniLM-L-6-v2/.no_exist/233902d25c440f23af6f7d6e94d2946bac0bee0a/modules.json
models/reranker/models--cross-encoder--ms-marco-MiniLM-L-6-v2/.no_exist/233902d25c440f23af6f7d6e94d2946bac0bee0a/preprocessor_config.json
models/reranker/models--cross-encoder--ms-marco-MiniLM-L-6-v2/.no_exist/233902d25c440f23af6f7d6e94d2946bac0bee0a/processor_config.json
models/reranker/models--cross-encoder--ms-marco-MiniLM-L-6-v2/.no_exist/233902d25c440f23af6f7d6e94d2946bac0bee0a/video_preprocessor_config.json
models/reranker/models--cross-encoder--ms-marco-MiniLM-L-6-v2/blobs/688882a79f44442ddc1f60d70334a7ff5df0fb47
models/reranker/models--cross-encoder--ms-marco-MiniLM-L-6-v2/blobs/7520992f25914d962f0e2fd0e0566fc33d19ec59
models/reranker/models--cross-encoder--ms-marco-MiniLM-L-6-v2/blobs/88bc4f74b33a2073abc9a66cb532b889448ac3ed
models/reranker/models--cross-encoder--ms-marco-MiniLM-L-6-v2/blobs/a2435fedfac32b9ad70f052d4f84007730cd3109
models/reranker/models--cross-encoder--ms-marco-MiniLM-L-6-v2/blobs/fb140275c155a9c7c5a3b3e0e77a9e839594a938
models/reranker/models--cross-encoder--ms-marco-MiniLM-L-6-v2/refs/main
```
