# Notes

- `full` needs recursive chunks, the app stores sentence chunks. Searching the same chunks with other switches would not be the measured setup.
- Each chunk already stores its `strategy`, so the copy can be checked without a new marker.
- Demo question 1 was the first choice for step 5. `full` answered it right, but sometimes with a quotation that is not word for word in the article. The three proximities question had no such case.
- A second Ollama for the test without a network needs `OLLAMA_MODELS=/usr/share/ollama/.ollama/models`; the default folder of the user is empty.
