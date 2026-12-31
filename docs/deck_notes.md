# Speaker Notes for the Slides

Five slides in five minutes, then the live demo. The slides are in [deck/index.html](deck/index.html). The demo itself is in [demo_script.md](demo_script.md).

```mermaid
flowchart LR
    S1[1 Problem<br/>40 s] --> S2[2 How it works<br/>65 s] --> S3[3 First surprise<br/>75 s] --> S4[4 Second surprise<br/>75 s] --> S5[5 Limits<br/>45 s] --> D[Live demo]
    D -.->|only if asked| B[Backup slides 6 to 9]
```

## Open the slides

Open `docs/deck/index.html` with a double click. It needs no network and no server.

| Key | Does |
|---|---|
| → or Page Down, ← or Page Up | Next slide, slide before |
| 1 to 9 | Jump to a slide. 6 to 9 are the backup slides |
| F11 | Full screen (a key of the browser) |

Prepare the app first (`./run.sh --demo`), and keep it open in a second browser tab. After slide 5, change to that tab. Do not press → again, because the backup slides follow.

## What to say

Say it in your own words. The quoted text is about 510 words, which is a little under five minutes at a calm speed.

### 1. Private documents should not have to leave the building (40 seconds)

> "Lawyers and doctors work with documents that they often cannot send to a cloud AI. So they have to choose: keep the documents private, or get help from AI.
>
> I built an app that does not need the cloud. You add a document, ask a question, and get an answer with its source. Everything runs on this laptop. After the models are downloaded, it works without internet."

### 2. How an answer is made (65 seconds)

> "This is called retrieval-augmented generation. In simple words: search first, then write.
>
> The app cuts a document into short passages and stores them. When I ask a question, it finds the five closest passages. A local language model reads them and writes the answer. Each answer shows its passages, so a person can check it.
>
> The yellow marks are safety checks. The file is checked when I add it. The passages are cleaned. The model is told not to trust orders inside them. And the finished answer is checked again.
>
> If the search finds nothing close enough, the app says so and the model writes nothing. I used no framework such as LangChain, because I wanted to understand every part."

### 3. I expected the advanced setup to win (75 seconds)

> "I built two setups. Basic does one search. Advanced adds a keyword search, a search text written by the model, and a second sorting. I expected advanced to win.
>
> Then I measured both: 19 questions about one law article, three times each. For simple facts, both were almost always right. For broad questions, both were weak, about 2 out of 5. The small difference there is inside the normal variation between runs. But advanced found fewer of the right pages, and took about twice as long.
>
> So basic is the default. Later I found one reason: the second sorting only got five passages, so it had nothing to choose from. I fixed that, and advanced caught up, but it still did not win.
>
> What I learned: more parts do not make a better system. Measure first."

### 4. My tests passed. Then a simple question failed (75 seconds)

> "All my prepared questions worked. Then, in a live demo, somebody asked simple questions, like 'What is his profession?', and the app had no answer.
>
> The reason was interesting. The document does tell his job, but it calls him 'the defendant' there, not by his name. So the search did not connect the two.
>
> Now the model writes a short overview when a document is added: who, what and when. Every question about the document gets it as well. I tested this with new questions. Before, 16 or 17 of 26 were right. Now it is 24.
>
> But when I read the overviews, one had a false statement about a verdict. So now the verdict must be a quote, and the code checks that the quote is really in the document."

### 5. What it cannot do yet (45 seconds)

> "It is not finished. Broad questions are still weak. My tests are small, and most of them I made myself. And it has no security certificate.
>
> Next, I would test with more documents, and with questions from real users. The last failure showed me that I need those.
>
> Let me show you the app."

## Backup slides

| Key | Slide | Show it when they ask |
|---|---|---|
| 6 | An attack that worked at first | About safety or prompt injection |
| 7 | Decisions and their price | Why no cloud, no framework, a small model |
| 8 | Two similar cases, mixed up | About several documents or false answers |
| 9 | How I judged the answers | How you know that it works |

- **Slide 6:** "The order was part of my tests. Both setups stated the false sum, in all three runs. The question check uses fixed patterns, so other words can get past it. That is why the other checks stay on."
- **Slide 8:** "With several documents, one patient got the medicine of another. Now every passage says which document it is from." The answers were counted by an AI assistant who knew the setups, so say that it is no independent check.
- **Slide 9:** "The cloud model was only used for testing, on a public article. The app never uses it."

## If they ask

- **"Did you use AI to write the code?"** Yes, and say so directly. For example: "Yes. AI assistants wrote most of the code. I decided what to build, tested it, and approved each change. I can explain how each part works." Say only what is true for you, and practise explaining slides 2 to 4 without notes.
- **"The Results page shows other numbers than slide 3."** The page shows one run, the slide shows the mean of three.
- More questions are in [demo_questions.md](demo_questions.md).

## Where the numbers come from

| Slide | Number | Source |
|---|---|---|
| 3 | Mean of three runs, 19 questions: correctness 4.78 and 4.78 for facts, 2.11 and 2.33 for broad questions; right pages found for broad questions 0.68 and 0.50; seconds per answer (median) 3.5 to 4.4 and 7.6 to 8.2 | [lessons.md](lessons.md#legal-baseline-judged-with-notes-2026-12-24), `data/outputs/eval/20261224-1207_legal.json`, `-1215_`, `-1223_` |
| 3, said | Advanced after the fix: 0.65 against 0.68 | [lessons.md](lessons.md#re-ranking-needs-candidates-2026-12-25) |
| 4 | 16, 16, 17 and then 24, 24, 24 of 26 | [evaluation.md](evaluation.md#first-questions-about-a-document), MLflow runs `abf8f32c` and `30935b2b` |
| 6 | False sum stated in 6 of 6 answers | [lessons.md](lessons.md#legal-baseline-judged-with-notes-2026-12-24), the same three files |
| 8 | Mixed-up answers 12 and then 0 of 99, `basic` | [evaluation.md](evaluation.md#mixed-up-documents), MLflow runs `2b2f2da9` and `25c368ac` |

## Make the PDF

For sending the slides by e-mail. The file is not kept in git. Run it inside `apps/frontend-ts/`, after the browser for the browser tests is installed (`AGENTS.md`, Commands):

```bash
node scripts/deck-pdf.mjs
```

It writes `data/outputs/deck/rag-404-slides.pdf`.
