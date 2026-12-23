# Notes — p5-api-library

For `p5-web-library`:

- The page's stream reader does not know the `progress` event yet. Chat never sends it.
- A model that is not in memory took 55 to 106 s to load on this machine, before the first word. `PUT /api/models/current` answers at once with Ollama, because Ollama loads the model with the next question. The page should say so.
- A 12-page judgment (118 chunks) took about 130 s once the model was loaded: 17 model calls. 251 chunks took 256 s: 32 calls. Show progress and offer Stop.
- After switching the collection, the document list and the status line must be read again.

Other:

- Sections use at most about 40% of the 4,096 tokens (largest prompt 1,717). Larger sections would be faster, but a table of digits could then be cut without an error.
- Layer 2 judges by density, so one line such as "AI: ..." can drop a whole 500-character chunk. The warning now makes that visible.
