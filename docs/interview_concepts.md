# AI Engineer Interview Concepts

> Simple explanations of the concepts behind RAG, vectors, MCP, and agentic AI.
> Written so you can explain any of these to a smart colleague who doesn't work in ML.
> Companion to `interview_prep.md` (which maps concepts to this project's code).

---

## Overview

```mermaid
mindmap
  root((AI Engineer\nInterview Topics))
    RAG Pipeline
      Ingestion
      Chunking
      Embedding
      Indexing
      Retrieval
      Generation
    Vectors
      What is a vector
      Distance metrics
      ANN search
    MCP
      Protocol basics
      Client-server model
      vs Function calling
    Agentic Patterns
      ReAct
      Plan-and-Execute
      Multi-Agent
      Tool use
```

Each section follows the same structure:

1. **Simple explanation** — what it is, in plain English
2. **How it works** — the mechanism, still accessible
3. **Gotchas** — where things break, the tradeoffs interviewers probe
4. **Sound bite** — a one-liner you can deliver in an interview

---

# Part 1: The RAG Pipeline

RAG stands for **Retrieval-Augmented Generation**. Think of it like an open-book exam: instead of answering from memory, the system looks up relevant passages first, then writes an answer based on what it found.

The pipeline has six stages. Each one is a place where things can go wrong — and interviewers will probe all of them.

```mermaid
flowchart LR
    A[Ingestion] --> B[Chunking]
    B --> C[Embedding]
    C --> D[Indexing]
    D --> E[Retrieval]
    E --> F[Generation]
```

---

## 1. Ingestion

### Simple Explanation

Getting documents into the system. Before you can search anything, you need to load it — PDFs, Word docs, text files, web pages, database records.

**Analogy**: Moving into a new house. Before you can find anything, you have to unpack the boxes. If you throw everything in a pile, good luck finding your keys later.

### How It Works

1. **Pick up the file** — accept uploads or connect to data sources
2. **Parse it** — extract text from the format (PDF, DOCX, HTML, etc.)
3. **Clean it** — remove headers, footers, page numbers, boilerplate
4. **Extract metadata** — title, author, date, source (useful for filtering later)

The output is clean, structured text ready for the next stage.

### Gotchas

| Problem | Why it happens | What to do |
|---------|---------------|------------|
| PDFs are a mess | PDFs are a display format, not a data format. Tables, columns, and images get scrambled | Use specialized parsers (pypdf, pdfplumber, unstructured). Test on real documents, not clean samples |
| Scanned documents | Image-based PDFs have no extractable text | OCR (Tesseract, or vision models). Accuracy varies |
| Boilerplate noise | Headers, footers, legal disclaimers pollute every page | Strip repeated patterns before chunking |
| Encoding issues | UTF-8 vs Latin-1 vs Windows-1252 | Normalize encoding early. `chardet` library helps detect it |

> **Sound bite**: "Ingestion is the most underrated stage. Garbage in, garbage out — if your parsing is bad, no amount of clever retrieval will save you."

---

## 2. Chunking

### Simple Explanation

Breaking documents into smaller pieces. You can't use a whole 200-page legal brief as one unit — it's too big to search meaningfully. Chunking splits it into passages that are small enough to be useful.

**Analogy**: Like cutting a sandwich into bite-sized pieces. You wouldn't try to eat a foot-long sub in one bite. But if you cut it too small, you can't tell it was ever a sandwich.

### How It Works

You split text into chunks of roughly equal size, with some **overlap** between adjacent chunks. Overlap is insurance — it prevents information from being split across two chunks and lost at the boundary.

Common strategies:

| Strategy | How it splits | When to use |
|----------|--------------|-------------|
| Fixed size (characters) | Every N characters, with overlap | Fast, simple, good default for exploration |
| Sentence boundaries | On sentence endings (`.!?`) | Respects grammar. Best for legal/medical |
| Paragraph boundaries | On blank lines or paragraph markers | Preserves document structure |
| Semantic | Groups sentences with similar meaning | Most sophisticated, slowest, often overkill |
| Token-based | Uses the model's tokenizer for exact token counts | When you need precise context window control |

### Gotchas

| Problem | Why it happens |
|---------|---------------|
| **Too big** (>1000 tokens) | Embedding averages away the meaning. You search for "contract termination" and get a chunk about hiring, firing, and office supplies — the embedding is a blurry average of everything |
| **Too small** (<100 tokens) | Loses context. You get "the defendant" with no mention of who that is |
| **No overlap** | A sentence split between two chunks loses its meaning at the boundary |
| **Markdown/tables** | Splitting a table mid-row makes it unreadable. Splitting markdown across headers breaks structure |

**The sweet spot**: Most production systems use 256–512 tokens with 10–20% overlap. Start there, measure retrieval quality, then tune.

> **Sound bite**: "Chunk size is the single biggest lever in a RAG system. Too big and your search is vague, too small and you lose context. I start at 512 tokens with 10% overlap and tune from there."

---

## 3. Embedding

### Simple Explanation

Translating text into numbers — specifically, a list of numbers called a **vector**. The magic is that text with similar *meaning* produces similar numbers. So "the cat sat on the mat" and "a feline rested on the rug" get nearly identical vectors, even though they share almost no words.

**Analogy**: Imagine a map where every concept has coordinates. "Dog" is at (2, 5). "Puppy" is at (2.1, 5.1) — very close, because they mean similar things. "Carburetor" is at (87, 3) — far away, because it means something completely different. Embedding models learn to place words and sentences on this map automatically.

### How It Works

1. Pass text through a neural network (like BERT or MiniLM)
2. The network outputs a fixed-length list of numbers (the vector)
3. Typically 384 or 768 dimensions — each dimension captures some aspect of meaning
4. Similar meaning → similar numbers → small distance between vectors

The key property: you can now use **math** to find similar text. Instead of fuzzy keyword matching, you compute the distance between vectors. This works across paraphrases, synonyms, and even different phrasings of the same question.

### Gotchas

| Problem | Why it happens |
|---------|---------------|
| **Domain mismatch** | A model trained on Wikipedia embeddings won't capture medical or legal jargon well. "Discovery" means something very different in law vs science |
| **Cross-language** | Most models are English-only. Multilingual models exist but are less precise per language |
| **Short queries** | A 5-word query has a different distribution than a 200-word passage. This mismatch hurts retrieval. HyDE (generate a hypothetical answer, embed that instead) is one fix |
| **Out-of-vocabulary** | New terms, acronyms, or slang may not be well-represented |

> **Sound bite**: "Embedding is where text becomes searchable by meaning instead of by keywords. The catch is that your embedding model has to understand the domain — a general model will miss legal nuances."

---

## 4. Indexing

### Simple Explanation

Organizing all those vectors so you can search them fast. If you have a million chunks and need to find the most similar ones to a query, comparing against all million one-by-one is too slow. Indexing builds a data structure that lets you skip most of them.

**Analogy**: A phone book. You don't read every name to find "Smith" — you jump to the S section. Vector indexes work the same way: they organize vectors so you can quickly narrow down to the neighborhood of likely matches.

### How It Works

The dominant algorithm is **HNSW** (Hierarchical Navigable Small World). It builds a multi-layer graph:

```mermaid
flowchart TD
    subgraph Top["Layer 3 — sparse, long jumps"]
        T1((A)) --- T2((Z))
    end

    subgraph Mid["Layer 2 — medium connections"]
        M1((A)) --- M2((F)) --- M3((M)) --- M4((T)) --- M5((Z))
    end

    subgraph Bot["Layer 1 — dense, precise neighbors"]
        B1((A)) --- B2((C)) --- B3((F)) --- B4((H)) --- B5((M)) --- B6((Q)) --- B7((T)) --- B8((Z))
    end

    T1 --> M1
    T2 --> M5
    M1 --> B1
    M2 --> B3
    M3 --> B5
    M4 --> B7
    M5 --> B8
```

- **Top layer**: Few nodes, long-range connections. Like taking the highway — fast but imprecise
- **Bottom layer**: Many nodes, short connections. Like local streets — slow but precise
- **Search**: Start at the top, greedily hop to the nearest node, drop down a layer, repeat. You zoom in from highway to neighborhood to specific house

### Gotchas

| Problem | Why it happens |
|---------|---------------|
| **It's approximate** | HNSW trades perfect accuracy for speed. You might miss the #1 best match 1% of the time |
| **Memory hungry** | The graph needs to fit in RAM. Million-scale indexes need GBs of RAM |
| **Build time** | Adding millions of vectors takes time. Not great for real-time updates |
| **Parameter tuning** | `M` (connections per node) and `ef` (search width) control the recall/latency tradeoff. Wrong settings = slow or inaccurate |

**The recall vs latency tradeoff**: This is the core indexing interview question. Higher recall (find more of the truly relevant results) means more computation (slower). In practice, 95% recall at 10ms latency is usually good enough.

> **Sound bite**: "Indexing is like building a phone book for vectors. HNSW is the go-to algorithm — it builds a layered graph where you start with highway jumps and zoom in to neighborhood streets. The tradeoff is that it's approximate: faster than brute force, but you might miss the occasional result."

---

## 5. Retrieval

### Simple Explanation

Given a user's question, find the most relevant chunks from your indexed collection. This is where the rubber meets the road — if retrieval fails, everything downstream is garbage.

**Analogy**: Like a librarian finding books for you. A bad librarian brings you the wrong books. No matter how good a reader you are, you can't write a good report from the wrong books.

### How It Works

1. Embed the user's query into a vector
2. Search the vector index for the K nearest neighbors (top-K results)
3. Return those chunks as context for the LLM

**Retrieval strategies**:

| Strategy | What it does | When to use |
|----------|-------------|-------------|
| **Top-K similarity** | Return the K chunks closest to the query vector | Default. Simple, fast |
| **Threshold filtering** | Only return chunks above a minimum similarity score | When you'd rather say "I don't know" than return garbage |
| **MMR (Maximal Marginal Relevance)** | Balance relevance with diversity — penalize near-duplicate results | When documents have repetitive boilerplate (legal, medical) |
| **Hybrid search** | Combine keyword search (BM25) with vector search | When you need both semantic matching AND exact term matching |

**Why hybrid search matters**: Pure vector search is bad at finding exact terms. If someone searches for "statute 42 USC § 1983", a vector search might return chunks about other civil rights statutes. BM25 would nail the exact citation. Hybrid gets you both.

### Gotchas

| Problem | Why it happens |
|---------|---------------|
| **Retrieval miss** | The right chunk exists but the query embedding doesn't match it. The #1 RAG failure mode |
| **Redundant results** | Top-5 chunks are all slight variations of the same passage. MMR fixes this |
| **Too much context** | Retrieving 20 chunks overwhelms the LLM. More isn't better — it dilutes the signal |
| **Stale data** | The documents changed but the index wasn't updated. The system confidently returns outdated information |

> **Sound bite**: "Retrieval is the most critical stage. If the right information isn't in the top results, the best LLM in the world can't save you. That's why hybrid search — combining keyword matching with semantic search — is becoming the production standard."

---

## 6. Generation

### Simple Explanation

The LLM reads the retrieved chunks and the user's question, then writes an answer. This is the part everyone sees — the final output.

**Analogy**: It's like a lawyer who has all the case files spread out on the desk (retrieved chunks) and now needs to write a memo answering the client's question. The memo should only cite what's in the files, not make things up.

### How It Works

1. Take the retrieved chunks and the user's question
2. Insert them into a **prompt template** — structured instructions for the LLM
3. The prompt typically says: "Here is some context. Answer the question based ONLY on this context. Cite your sources."
4. The LLM generates a response, ideally grounded in the provided context

**Prompt engineering for RAG** is critical:

```
[System] You are a legal research assistant. Answer based only on the provided context.
         If the context doesn't contain enough information, say so.

[Context]
Chunk 1: [retrieved passage with source citation]
Chunk 2: [retrieved passage with source citation]
...

[Question] What are the requirements for filing a motion to dismiss?

[Instructions]
- Answer based only on the provided context
- Cite the chunk number for each claim
- If you're unsure, say so
```

### Gotchas

| Problem | Why it happens |
|---------|---------------|
| **Hallucination** | The LLM ignores the context and fabricates an answer. This is the #1 concern in production RAG |
| **Lost in the middle** | LLMs pay more attention to the beginning and end of context, ignoring middle content. If your best chunk is in the middle, it might get overlooked |
| **Context window limits** | You can only fit so many chunks. GPT-4: ~128K tokens. Llama 3: ~8K-128K depending on version. Overflow = truncation |
| **Over-reliance on retrieval** | If the retrieved chunks are wrong but the LLM trusts them anyway, you get confident wrong answers |

**Anti-hallucination defenses**:
- Low temperature (0.1–0.3) — less creative, more faithful to context
- Explicit citation instructions — force the model to reference specific chunks
- Fallback — if no chunks meet the quality threshold, return "I don't have enough information" instead of guessing
- Post-generation verification — check that cited chunks actually exist and support the claims

> **Sound bite**: "Generation is where most people focus, but it's actually the last line of defense. The real work happens upstream in retrieval. That said, prompt engineering — explicit citation instructions, low temperature, and abstention when unsure — is your safety net against hallucination."

---

# Part 2: Vectors & Embeddings Deep Dive

Vectors are the backbone of everything in modern search and RAG. Here's a deeper look.

## What Is a Vector?

A vector is just a list of numbers. An embedding model takes a piece of text and outputs something like:

```
"contract termination" → [0.23, -0.87, 0.45, 0.12, ..., -0.33]
                           \____________________________________/
                                       384 numbers
```

Each number represents a dimension of meaning. Nobody knows exactly what each dimension means — the model learns them during training. But collectively, they capture the "position" of that text in a high-dimensional meaning space.

**Key insight**: Text that means similar things ends up close together in this space. Text that means different things ends up far apart.

```mermaid
graph TD
    subgraph Meaning Space["2D Simplification of Vector Space"]
        A["'employee fired'"] ---|"close"| B["'worker terminated'"]
        A ---|"far"| C["'apple pie recipe'"]
        B ---|"far"| D["'car engine repair'"]
        C ---|"close"| E["'baking instructions'"]
    end
```

## Distance Metrics: How We Measure "Similar"

Three ways to measure how close two vectors are:

| Metric | How it works | When to use | Intuition |
|--------|-------------|-------------|-----------|
| **Cosine similarity** | Measures the angle between vectors, ignoring their length | Most common for text. Default choice | "Do they point in the same direction?" |
| **Euclidean (L2)** | Straight-line distance between the two points | When vector magnitude matters | "How far apart are they?" |
| **Dot product** | Multiply corresponding dimensions and sum | When vectors are normalized, identical to cosine. Simpler to compute | "Combination of direction AND magnitude" |

**Interview tip**: "I use cosine similarity by default for text search because it cares about the direction (meaning) and ignores the magnitude (which can vary with text length). If you normalize your vectors first, cosine and dot product give the same ranking."

## Embedding Model Evolution

```mermaid
flowchart LR
    W["Word2Vec\n2013\nSingle words\n100 dims"] --> B["BERT\n2018\nContext-aware words\n768 dims"] --> S["Sentence Transformers\n2019\nFull sentences\n384-768 dims"] --> O["OpenAI\nada-002\n2022\n2048 dims"] --> M["Modern\nE5, BGE, GTE\n2024-26\n1024+ dims"]
```

| Generation | What changed | Tradeoff |
|------------|-------------|----------|
| Word2Vec | One vector per word. "Bank" = same vector for river bank and financial bank | Fast, but no context |
| BERT | Same word gets different vectors based on surrounding context | Better, but designed for sentence pairs, not search |
| Sentence Transformers | Purpose-built for comparing sentences. The standard for RAG | Sweet spot of quality vs cost |
| OpenAI / API models | Larger, trained on more data. Best quality | Requires API calls (privacy concern) |
| Modern open models (E5, BGE, GTE) | Match or exceed API model quality, run locally | Larger models need more RAM |

## ANN Search vs Exact Search

| | Exact Search | ANN (Approximate Nearest Neighbor) |
|---|---|---|
| **How** | Compare query against every single vector | Use an index (HNSW, IVF) to skip most vectors |
| **Accuracy** | 100% — always finds the true nearest | 95-99% — might miss the #1 result occasionally |
| **Speed** | O(N) — linear in collection size. 1M vectors = 1M comparisons | O(log N) — logarithmic. 1M vectors ≈ 20 comparisons |
| **When to use** | <100K vectors, or when you absolutely need perfect results | >100K vectors, or when latency matters (almost always) |

**The dirty secret of ANN**: It's called "approximate" because it sometimes misses results. In practice, with good parameters, it's 99%+ accurate and 100x faster. Everyone uses it.

> **Sound bite**: "Vectors turn the fuzzy problem of 'find me similar text' into a math problem — find me nearby points in high-dimensional space. The embedding model determines how good your meaning-capture is, and the index (usually HNSW) determines how fast you can search."

---

# Part 3: MCP (Model Context Protocol)

## What Is MCP?

**Model Context Protocol** is an open standard (released by Anthropic in late 2024) that defines how AI models connect to external tools, data sources, and services. Think of it as **USB-C for AI** — before USB-C, every device had a different cable. Before MCP, every AI-to-tool integration was custom-built.

**Analogy**: Imagine if every time you got a new phone, you had to buy a unique charger that only worked with that phone. That was the AI tool world before MCP — every model had its own way of calling tools. MCP standardizes the connection so any model can talk to any tool.

## The Problem It Solves

Before MCP, connecting an LLM to your database looked like this:

```
Model A + Database → custom integration code
Model A + File system → different custom integration code
Model B + Database → yet another custom integration code
```

Every model × every tool = custom work. Not scalable.

MCP says: **tool providers build one MCP server, and any model that speaks MCP can use it.**

```
Model A ─┐
Model B ─┼── MCP Protocol ── MCP Server (Database)
Model C ─┘
```

## How It Works

```mermaid
flowchart LR
    subgraph Client["MCP Client (e.g., Claude, Cursor)"]
        LLM[LLM] --> DM[Discovery:\nWhat tools are available?]
        DM --> TC[Tool Call:\nExecute a specific tool]
    end

    subgraph Server["MCP Server (e.g., database connector)"]
        T1["Tool: query_db"]
        T2["Tool: list_tables"]
        R1["Resource: schema"]
        P1["Prompt: sql_helper"]
    end

    TC <-->|"JSON-RPC\nover stdio/SSE"| T1
    TC <--> T2
    DM <--> R1
```

**Three things an MCP server can expose**:

| Concept | What it is | Example |
|---------|-----------|---------|
| **Tools** | Functions the model can *call* to take action | `query_database(sql)`, `read_file(path)`, `search_web(query)` |
| **Resources** | Data the model can *read* (think: files, records) | Database schema, API documentation, user preferences |
| **Prompts** | Reusable prompt templates the server provides | "You are a SQL assistant. Here is the schema: ..." |

**The client-server relationship**:
- **MCP Client**: The AI application (Claude Desktop, Cursor IDE, etc.). It discovers what tools are available and decides when to call them
- **MCP Server**: A lightweight program that wraps a specific capability (database, file system, web search, etc.). It describes its capabilities and executes tool calls

**Communication**: JSON-RPC over stdio (local) or SSE (remote). Simple, stateless, easy to implement.

## MCP vs Function Calling vs Plugins

| | MCP | Function Calling (OpenAI) | Plugins (ChatGPT) |
|---|---|---|---|
| **What** | Open standard protocol | Per-model API feature | ChatGPT-specific marketplace |
| **Who defines tools** | Anyone — it's an open protocol | The application developer | OpenAI-approved plugin devs |
| **Transport** | Standardized (stdio, SSE) | HTTP API calls | HTTP API calls |
| **Scope** | Any AI model that implements the client | Specific to the model's API | Specific to ChatGPT |
| **Analogy** | USB-C (universal standard) | Lightning cable (Apple-specific) | App Store (curated marketplace) |

**Why MCP matters**: It's the first genuinely open standard for AI-tool interaction. A company can build one MCP server for their internal database, and it works with Claude, GPT, Gemini, or any future model that supports MCP. No more lock-in.

## Gotchas

| Problem | Why it matters |
|---------|---------------|
| **Security** | An MCP server gives the model real-world access (database, files, APIs). Sandbox carefully |
| **Still maturing** | The spec is evolving. Not every tool supports it yet. Some features (streaming, auth) are still being standardized |
| **Latency** | Every tool call adds a round trip. Complex agent workflows can make 10+ sequential calls |
| **Error handling** | Tools fail. Databases timeout. APIs return errors. The model needs to handle failures gracefully |
| **Discoverability** | The model can only use tools it knows about. Bad tool descriptions = the model won't use them, or uses them wrong |

> **Sound bite**: "MCP is to AI tool integration what USB-C was to device charging — a universal standard that replaces a thousand custom connectors. Any tool that speaks MCP can be used by any model that supports MCP. It's the infrastructure layer that makes agentic AI practical."

---

# Part 4: Agentic Patterns

## What Makes Something "Agentic"?

A regular pipeline is like a **script** — fixed steps, no decisions. An agent is like a **smart employee** — you give them a goal, and they figure out the steps.

| Pipeline | Agent |
|----------|-------|
| Fixed sequence of steps | Decides what to do next based on observations |
| No feedback loops | Can retry, change approach, ask for help |
| Single pass | Iterative — loops until the goal is met or it gives up |
| Predictable | Flexible, but harder to debug |

**The spectrum**:

```mermaid
flowchart LR
    S["Simple\nChain\n(fixed steps)"] --> R["ReAct\nAgent\n(think-act-observe)"] --> P["Plan &\nExecute\n(strategic)"] --> M["Multi-\nAgent\n(specialized teams)"]

    style S fill:#9f9,stroke:#6a6
    style R fill:#ff9,stroke:#aa6
    style P fill:#f96,stroke:#a63
    style M fill:#f66,stroke:#a33
```

More agentic = more powerful, but also more unpredictable, expensive, and hard to debug.

## Function Calling / Tool Use (The Foundation)

Before you can have agents, you need **tool use** — the ability for an LLM to call external functions.

**How it works**:

1. You give the model a list of available tools with descriptions
2. The model decides which tool to call and with what arguments
3. You execute the tool and give the result back to the model
4. The model incorporates the result into its response

```
Model: "I need to look up the weather. I'll call get_weather(city='London')."
Tool:  { temperature: 15, condition: "rainy" }
Model: "The weather in London is 15°C and rainy."
```

**This is the building block**. Every agentic pattern builds on top of function calling.

**Gotcha**: The model might call the wrong tool, pass invalid arguments, or call tools it doesn't have access to. Validation is essential.

## ReAct (Reason + Act)

**The simplest agentic pattern**. The model alternates between thinking and acting:

```
Thought: I need to find the revenue for Q3 2024.
Action:  query_database("SELECT revenue FROM quarterly_reports WHERE quarter='Q3' AND year=2024")
Observation: $4.2M

Thought: I also need Q3 2023 for comparison.
Action:  query_database("SELECT revenue FROM quarterly_reports WHERE quarter='Q3' AND year=2023")
Observation: $3.8M

Thought: Now I can answer the question.
Answer: Q3 2024 revenue was $4.2M, up 10.5% from Q3 2023's $3.8M.
```

**The loop**: Think → Act → Observe → Think → Act → ... until done.

**Good for**: 1-5 step tasks where the model needs to gather information before answering. Research questions, debugging, data lookups.

**Weakness**: Can get stuck in loops. No global plan — just reacts step by step. Expensive if it takes many iterations.

## Plan-and-Execute

**More strategic than ReAct**. The model first creates a full plan, then executes it step by step.

```
Goal: "Write a competitive analysis report"

Plan:
1. Research our product's features
2. Research competitor A's features
3. Research competitor B's features
4. Compare pricing
5. Identify gaps and advantages
6. Write the report

Execute step 1 → Execute step 2 → ... → Execute step 6
```

**Why it's better for complex tasks**:
- The model sees the big picture before starting
- Steps can be executed in parallel if they're independent
- The plan can be revised mid-execution if new information emerges

**Weakness**: Overkill for simple tasks. The planning step adds latency and can be wrong.

## Multi-Agent Systems

**Multiple specialized agents that collaborate**. Each agent has its own tools, personality, and expertise.

```mermaid
flowchart TD
    C[Coordinator Agent] --> R[Research Agent\nTools: web_search, db_query]
    C --> W[Writer Agent\nTools: draft, edit]
    C --> V[Verifier Agent\nTools: fact_check, cite]
    R --> C
    W --> C
    V --> C
```

**When to use**:
- Complex workflows with distinct phases (research → write → review)
- Different expertise needed (one agent for SQL, another for writing)
- Quality gates (one agent produces, another validates)

**Weakness**: Coordination overhead. Agents can disagree. Debugging is hard — which agent made the mistake? Expensive — multiple LLM calls per task.

## Agentic RAG

When you give an agent RAG capabilities:

| Classical RAG | Agentic RAG |
|--------------|-------------|
| Retrieve once, generate once | Retrieve multiple times, decide when to stop |
| Fixed query | Agent can reformulate, decompose, or expand queries |
| Single source | Agent can search multiple sources (vector DB, web, APIs) |
| No self-correction | Agent can verify its own answer and retry |

**The agent loop for RAG**:

```mermaid
flowchart TD
    Q[User Question] --> A[Agent]
    A -->|Decompose| Q1[Sub-query 1]
    A -->|Decompose| Q2[Sub-query 2]
    Q1 --> R1[Retrieve + Generate]
    Q2 --> R2[Retrieve + Generate]
    R1 --> A
    R2 --> A
    A -->|Sufficient?| |Yes| F[Final Answer]
    A -->|Sufficient?| |No| R3[Refine query → retrieve again]
    R3 --> A
```

## Memory in Agents

| Type | What it stores | Example |
|------|---------------|---------|
| **Short-term** | Current conversation context | "The user asked about X, then Y" |
| **Working** | Scratchpad for the current task | Intermediate results, pending steps |
| **Long-term** | Persistent knowledge across sessions | User preferences, learned facts, past interactions |

**Why it matters**: Without memory, every conversation starts from scratch. With it, agents can build on past interactions, remember user preferences, and avoid repeating work.

## Gotchas for All Agent Patterns

| Problem | Why it's dangerous |
|---------|-------------------|
| **Infinite loops** | Agent gets stuck retrying the same failed action forever. Always set max iterations |
| **Cost explosion** | Each step = LLM call. A 10-step agent task costs 10x a single call. Monitor and budget |
| **Unpredictable behavior** | Agents can take unexpected paths. Hard to test, hard to debug, hard to guarantee behavior |
| **Tool misuse** | Agent calls tools with wrong arguments, or calls dangerous operations (DROP TABLE) |
| **Compounding errors** | One bad step feeds into the next. Early mistakes cascade into completely wrong conclusions |

> **Sound bite**: "Agents are the most exciting and most dangerous pattern in AI. They're powerful because they can plan, iterate, and self-correct. They're dangerous for the same reason — you lose predictability. Production agent systems need guardrails: max iterations, tool permissions, cost limits, and human-in-the-loop for high-stakes decisions."

---

# Part 5: Cross-Cutting Interview Topics

## RAG vs Fine-Tuning vs Prompting

| Approach | What it does | When it wins | When it loses |
|----------|-------------|-------------|---------------|
| **Prompting** | Give the model instructions in the prompt | Quick tasks, general knowledge, prototyping | Domain-specific knowledge, changing facts |
| **RAG** | Inject relevant documents into the prompt | Changing knowledge, citations needed, auditability | When documents don't exist, or real-time web data needed |
| **Fine-tuning** | Retrain (part of) the model on your data | Style/format adaptation, specialized task performance | Updating knowledge (requires retraining), expensive |

**The real answer**: Use all three together. Fine-tune for style and task competence, RAG for knowledge, prompting for instructions and guardrails.

## Debugging a Bad RAG Answer

When the answer is wrong, don't guess — diagnose:

```mermaid
flowchart TD
    Q[Bad Answer] --> R{Was the right chunk\nin top-K results?}
    R -->|No| E[Retrieval Problem]
    R -->|Yes| G[Generation Problem]

    E --> E1[Bad embedding model?]
    E --> E2[Wrong chunk size?]
    E --> E3[Query mismatch?]
    E --> E4[Need hybrid search?]

    G --> G1[Bad prompt?]
    G --> G2[Too much/little context?]
    G --> G3[Model too weak?]
    G --> G4[Temperature too high?]
```

**The one-sentence debugging framework**: "Check retrieval first — if the right information isn't there, fix the retriever. If it is there but the answer is still wrong, fix the generator."

## Latency Budgets

A typical RAG query breaks down like this:

| Stage | Typical time | Notes |
|-------|-------------|-------|
| Embed the query | 50–200ms | Can be cached for repeated queries |
| Vector search | 5–50ms | ANN is fast; exact search on small corpora is fine too |
| (Optional) Re-rank | 100–300ms | Cross-encoder. Only worth it if retrieval quality is a bottleneck |
| LLM generation | 500–5000ms | **This dominates**. Streaming makes it feel faster |
| **Total** | **0.5–5s** | 2-3s is the sweet spot for user experience |

**Optimization priorities** (in order of impact):
1. Stream LLM output (makes 5s feel like 1s)
2. Cache embeddings and responses (eliminates work for repeated queries)
3. Use a faster/smaller model (often good enough)
4. Reduce context length (fewer chunks = faster generation)
5. Pre-compute embeddings at ingestion time (not query time)

## Cost Optimization

| Strategy | How it helps |
|----------|-------------|
| **Cache aggressively** | Embedding cache (SHA256 keyed) and response cache (prompt + model keyed). Same query twice = free the second time |
| **Use smaller models** | A 7B model is often good enough. Don't use a 70B model for simple QA |
| **Batch embeddings** | Embed 32–64 documents at once instead of one-by-one |
| **Tiered retrieval** | Quick first pass, expensive re-rank only if needed |
| **Quantization** | 4-bit models run 2-3x faster with minimal quality loss |

## Safety and Guardrails

| Concern | What to do |
|---------|-----------|
| **Hallucination** | Citation enforcement, abstention on low confidence, post-generation verification |
| **Prompt injection** | Sanitize user input, separate instructions from data, use system prompts carefully |
| **Data leakage** | Access control on documents, per-user retrieval, audit logs |
| **Toxic output** | Output filtering, content moderation layer |
| **Malicious tool use** | Permission system for agent tools, human-in-the-loop for destructive operations |

> **Sound bite**: "Safety in RAG systems is defense-in-depth: good retrieval reduces hallucination risk, explicit prompts enforce citation, and fallback mechanisms let the system say 'I don't know' rather than guessing. No single layer is sufficient — you stack them."

---

## Quick Reference: All Sound Bites

| Topic | Sound Bite |
|-------|-----------|
| RAG overall | "RAG is like an open-book exam — the system looks up relevant passages before answering, instead of relying on memory alone" |
| Ingestion | "Garbage in, garbage out. If your parsing is bad, no amount of clever retrieval will save you" |
| Chunking | "Chunk size is the single biggest lever — too big and search is vague, too small and you lose context" |
| Embedding | "Embedding is where text becomes searchable by meaning instead of by keywords. Your model has to understand the domain" |
| Indexing | "HNSW builds a layered graph — highway jumps at the top, local streets at the bottom. Approximate but 100x faster than brute force" |
| Retrieval | "Retrieval is the most critical stage. If the right info isn't in the top results, the best LLM can't save you" |
| Generation | "Prompt engineering is your safety net — explicit citation, low temperature, and abstention when unsure" |
| Vectors | "Vectors turn 'find similar text' into a math problem — find nearby points in meaning space" |
| MCP | "MCP is USB-C for AI — a universal standard that replaces a thousand custom connectors between models and tools" |
| Agents | "Agents are powerful because they plan and self-correct. Dangerous for the same reason — you lose predictability" |
| Debugging | "Check retrieval first. If the info isn't there, fix the retriever. If it's there but the answer is wrong, fix the generator" |
| Safety | "Defense-in-depth: good retrieval, citation enforcement, and fallback mechanisms. No single layer is sufficient" |
