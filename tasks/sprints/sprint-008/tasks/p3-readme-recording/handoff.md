# Handoff

## What changed

- `README.md`: one sentence and the link to the clip, between the introduction and "The Problem".

## How to verify

- Open the project page on GitHub without signing in. The clip stands above "The Problem" and plays.

## Checked

- The uploaded file is byte for byte the same as `data/outputs/demo/rag-404-demo.mp4`.
- GitHub turns the top of `README.md` into a page with one video player (its Markdown service, signed in).

## Not run

- Before the push, the link itself gives 404 to someone who is not signed in. Whether visitors can play the clip must be checked after the push.
- `make check`: only text in `README.md` and `tasks/` changed.
