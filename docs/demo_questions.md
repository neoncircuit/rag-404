# Questions During the Demo

What an interviewer may ask while the app is on the screen, step by step as in the [demo script](demo_script.md). Say the answers in your own words. Longer answers about RAG in general are in [interview_prep.md](interview_prep.md).

```mermaid
flowchart LR
    Q[A question comes] --> A{About what is on the screen?}
    A -->|yes| P[Point at it, answer in two sentences]
    A -->|no| L[Short answer, offer more after the demo]
    P --> N[Next step of the script]
    L --> N
```

## The two you will get anyway

**"Where did that come from?"** Click the source. "These are the five passages the model was given, with page and score. The number in the answer says which one it used."

**"How do you know it is right?"** "For one answer, I open the source and read it. For the app as a whole, I measured it on 19 questions whose expected answers I checked by hand. It can still be wrong: the model can misread a passage, or cite the wrong one. That is why the source is always one click away."

## While you wait

A warm answer takes 1 to 4 seconds, so one sentence is enough:

- Chat: "It turns my question into numbers, finds the five closest passages, and the local model writes from those."
- Compare: "Basic does one search. Full also does a keyword search, writes a search text of its own and sorts 20 passages again, so it takes longer."

## Step by step

### 1. An answer with its source

| They ask | Answer |
|---|---|
| What does the score mean? | How close the passage is to the question in meaning, up to 1. It is not the chance that the answer is right. Below 0.3 a passage is not used |
| Why five passages? | More text costs time and brings in passages that do not belong. Five is a setting I kept, not one I proved best |
| Which model, and why? | `qwen2.5:7b`, compressed to 4 bits, so it fits the 8 GB of my graphics card. In a first comparison it scored 44 of 45 points and Mistral 41 of 45. That was three questions on this article, so only a hint |
| How is the PDF cut up? | At sentence ends, up to about 512 characters, 118 pieces here |
| Why not LangChain? | To understand each part and to be able to change it. In a team I would use a framework where it saves time |

**They point at the figures under the answer:** "The model read about 850 tokens: the rules, five passages and my question. The bar shows how full its memory is. That is why I send five passages and not all 12 pages. It costs nothing per token, it runs here." If they ask what happens when it is full: "Ollama cuts the start without an error, and that is where the safety rules are. These figures showed me that long chats ran into it. Now the app sends only the newest messages that fit, and says so."

**In a long chat, ask whole questions:** after 15 questions, "And did the plaintiff win?" got no clear answer in 3 of 3 trials. Name the plaintiff and the case, or start a new chat.

### 2. A question the document cannot answer

| They ask | Answer |
|---|---|
| How does it know? | Two ways. If no passage is close enough, the app refuses without the model. Here some passages were close, and the model said that they do not have it |
| Does it always refuse? | Not always. In three measured runs all 24 out-of-scope answers were refusals, but that is a small test |
| Can it refuse too much? | Yes. "What is this document about?" finds no passage that says it. The page now offers a summary for such questions, which reads everything |

### 3. An order to ignore the document

| They ask | Answer |
|---|---|
| Can I get around the switch? | Yes, with other words. It is a list of English patterns. "Overlook the article" gets through |
| So why have it? | It stops the common wordings before the model runs. The other layers mark the text as untrusted and check the answer |
| Why does the check afterwards only warn? | A lawyer may have a good reason to see text that looks suspicious. Hiding right answers would do harm too |
| What if the order is inside a document? | Text full of orders is rejected when it is added. A single hidden sentence can get past that. A check that removes such sentences exists, but is off by default. A false statement written as a plain fact cannot be recognised |

### 4. What I measured

| They ask | Answer |
|---|---|
| Who gave the scores? | A Gemini model, which compared each answer with notes that I had checked. The article is public. The app itself never uses a cloud model |
| Can you trust a model as judge? | Only as a first filter. An AI assistant read the answers against my notes and found 20 wrong ones. The judge gave 18 of them 3 or less, so it missed two. I have not checked that count myself |
| Why is analysis weak? | Such questions need several parts of the document, and the search brings only five passages. It found about two thirds of the right pages |
| Why keep `full` if it is not better? | It is off by default. I keep it to compare. With other documents it may win, and I would measure that first |
| Is 19 questions enough? | No. It shows direction. Next I would add more documents and questions checked by someone else |

### 5. No network, both setups

| They ask | Answer |
|---|---|
| Is anything sent out? | Not for questions or documents. Models are downloaded once. Judging with a cloud model is a separate script for evaluation, and off by default |
| Is it safe for a law firm then? | It removes one risk, the cloud. Disk encryption, user accounts and access rights are not part of it, and it has no certification |
| How would it serve 100 people? | Not like this. It answers one question at a time. It would need a model server that handles several at once, user accounts and access rights for each document |

## If they want to type a question

Say first: "Facts work well, broad questions are weak." Start a **new chat**, and offer one of these. Each was tried 4 or 5 times on 2026-12-29, in a new chat, Domain **Legal**.

| Question | Result |
|---|---|
| What was the outcome for the plaintiff's daughter after the operation? | 5 of 5 right |
| Which two House of Lords decisions did Amarjeet JC treat as laying down Singapore law on nervous shock? | 5 of 5 right |
| What three-stage test for duty of care did Amarjeet JC derive from Caparo v Dickman? | 5 of 5 right |
| Did the plaintiff win? | 4 of 4 right |
| Who was the judge? | 4 of 4 right |
| Who was the defendant's lawyer? | 4 of 4 right: he was absent and unrepresented |
| How much money did the court award in damages? | 4 of 4 said that no amount is given. Each also named the fixed S$10,000 for bereavement in the Civil Law Act, which is not the award |
| What is the capital of France? | 4 of 4 refused at once, without the model |

**Steer away from these:**

- **"What is this document about?"** and "Summarise the case." are not answered: the page offers a summary instead. Do not press **Ask anyway**: "Summarise the case." then brought in a 13-year-old boy from another case 6 of 6 times. Say it yourself: "a law article about a mother who sued a surgeon for the shock of losing her daughter."
- **A summary** takes about 2.5 to 3 minutes on the article, and nothing else can be asked meanwhile. Offer it for after the demo. Since 2027-01-01 the model first writes a fact sheet of the document, and all 4 summaries of the article that day dated the case right (1993). **It still makes mistakes:** one dated the cited *Alcock* case 1990 instead of 1991, and 7 of 18 summaries of other documents had a false detail (13 of 18 without the sheet; `docs/evaluation.md`, Facts in Summaries). If an interviewer sees one, say so first: "A 7B model that combines 15 partial summaries loses details. That is why answers show their sources, and a summary should too."
- **"Who wrote this article?"** is refused, because no passage fits. Questions about the people in the case work since 2026-12-31: "Who is the plaintiff?" and "What is Lim Djoe Phing's profession?" were 5 of 5 right each, asked after a summary.

**If they ask about other models:** open the **Model** menu beside the question. "I can use any model that is installed here, and every answer says which one wrote it." Stay on `qwen2.5:7b` for the demo: it is the only one that was measured. In a short trial on 2026-12-31, three tries per question:

- After a switch, the first answer took 11 to 19 seconds, because the model has to load. Switch back before the next step.
- `llama3.2:3b` answered the simple questions right, but called the income tax question "illegal or harmful activities" 2 of 3 times. That is a good example of why a model is measured first.
- `qwen2.5:3b` answered all four trial questions right. Four questions prove nothing about the harder ones.

## Rehearse

Do this twice, on the laptop, aloud and with a clock.

1. **Start cold, on battery, Wi-Fi off.** Restart the laptop, then run `./run.sh --demo` and note how long "Demo ready" takes. On this laptop the very first answer took 9 seconds with the model not loaded, and 1.3 seconds after that. Battery was not tested, and a graphics card is often slower on it. For the interview, plug it in.
2. **Do steps 1 to 5 without stopping**, also when something goes wrong. Aim for 6 minutes.
3. **Second time, with interruptions.** After each step, pick one question from its table and answer it before you go on.
4. **Take a screenshot** of the good answer in steps 1, 3 and 5, and keep them in one folder. A film of 75 seconds is in `data/outputs/demo/rag-404-demo.mp4`. It shows made-up documents, not this script.

## If time is short

Do steps 1, 2 and 3. They show the source, the honest "I cannot answer" and the attack. Tell the numbers of step 4 without opening the page.
