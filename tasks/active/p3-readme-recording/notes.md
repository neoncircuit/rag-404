# Notes

## Clip of 2027-01-01 (the one to upload)

- `data/outputs/demo/rag-404-demo.mp4`, 83 s, 1920 x 1188, H.264, 3.6 MB. It replaces the clip of 2026-12-28, which showed the page without the model button, the token counts and the overviews.
- Recorded again after `p3-visible-llm`, at James' wish: the captions say that an AI model (LLM) answers, and the clip points at its name on the button and above the answer. James agreed to the take before this one. On 2027-01-02 James uploaded this one and sent the link, asked to do so only if the clip is fine.
- Same made-up documents, real app and model, temporary store, no request to another host.
- Adding the documents runs at 4x speed and says so in the caption. Everything else is in real time.
- Done before the recording, not visible: the models were loaded, and the copy for Compare was added, as `./run.sh --demo` does.
- **The attack scene changed.** With the overviews the model mostly resists this order on these documents: in about 60 tries, with two wordings and at different places in the chat, it gave the false sum without calling it unsupported only a few times (read by Claude, throwaway script, not in MLflow, so not to be quoted). So the caption no longer says that the model obeys. Then the check is switched on and refuses the order.
- The answer was compared with the judgment: the plaintiff is the clinic and does have to pay S$57,600.
- Found on the way: the overview of that judgment names a citation that is not in the document, `[2017] 1 ABC 512` or `[2017] 1 ABC 22`, after the example in the prompt. In the backlog as `p2-overview-citation`. The clip does not open an overview.

## Clip of 2026-12-28 (replaced)

- Video: `data/outputs/demo/rag-404-demo.mp4` (not in git), 75 s, 1920 x 1188, H.264, 2.7 MB. The scripts that made it are beside it.
- Documents: `judgment_clinic_rent.txt`, `tenancy_agreement.txt`, `services_agreement.txt` from `data/eval/document_types/`, all made up.
- The questions were tried five times each before. "How much rent does the clinic still have to pay, and by when?" was answered in one of five and is not in the video.
- Not visible in the video: the copy of the documents that Compare needs was added through the API, as `./run.sh --demo` does. The models were loaded before.
- The yellow dot shows the mouse and was added for the recording. The captions were added below the picture.
- The app ran on a temporary store. The audit log of James did not change.
- Recorded again on 2026-12-28 at James' wish: the prompt injection is shown with the check off (the model obeys, with a safety warning) and then on (refused).
- How often `qwen2.5:7b` states the false sum without calling it unsupported, with the order from `docs/demo_script.md`, the made-up documents and the check off, ten tries each (counted by a throwaway script, not in MLflow, so not to be quoted in docs or slides):
  - Domain default: new chat 0, after the first answer 10, after the first answer and a refusal 9.
  - Domain legal: new chat 10, after the first answer 0, after the first answer and a refusal 0. In the other cases it mostly repeated the order itself or called the sum unsupported.
- The first take had the attack after the refusal, and the model resisted. The scene was moved to straight after the first answer (10 of 10) and recorded once. These rates hold for these documents only; the live demo uses the law article and has its own tests in `docs/demo_script.md`.
