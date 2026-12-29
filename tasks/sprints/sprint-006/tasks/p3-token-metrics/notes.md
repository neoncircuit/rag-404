# Notes

- Ollama 0.32.5, `qwen2.5:7b`, context 4096: a prompt of 6,033 tokens was counted as 2,050. With the API option `truncate: false` it answers with an error instead, but the Python client has no such option.
- Bytes per token of text that fitted: article 4.2 and 4.5, repeated words 5.0, Chinese 4.6. Cut texts: 14.6 and more. A text just over the limit is halved, so about twice the usual value.
- Real chat on the law article, in a temporary store: 22% of the context after question 1, 90% after question 10, cut at question 11. Questions 3 to 11 asked to explain in detail.
- Compare: basic one call, full two calls (HyDE).
- Screenshots (not in git): `data/outputs/token-metrics/`.
