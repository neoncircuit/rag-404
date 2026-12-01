# Fine-Tuning a Local LLM for Domain-Specific Documents

## Overview

Out-of-the-box LLMs like Mistral or Gemma are general-purpose models. They perform well on broad tasks but may miss domain-specific reasoning patterns — like interpreting legal citations, summarizing case findings, or extracting medical diagnoses.

**Fine-tuning** adapts a pre-trained model to your specific domain using a small dataset of examples. With **QLoRA** (Quantized Low-Rank Adaptation), you can fine-tune a 7B model on a consumer GPU with as little as 8 GB VRAM — the same RTX 3070 Ti this project targets.

> **Privacy note:** Fine-tuning runs entirely offline. Your documents never leave your machine.

---

## When to Fine-Tune

Fine-tuning is worth the effort when:

- The model consistently misunderstands domain terminology (legal citations, medical codes)
- You need a specific output format (structured case summaries, SOAP notes)
- You have 50+ examples of good question–answer pairs from your documents
- RAG retrieval quality is already good but generation quality is lacking

If RAG retrieval is the bottleneck (wrong chunks returned), fix the retrieval pipeline first — fine-tuning won't help with that.

---

## How It Works

```mermaid
flowchart TD
    A[Collect domain documents] --> B[Generate Q&A pairs]
    B --> C[Format as instruction dataset]
    C --> D[QLoRA fine-tuning]
    D --> E[Merge adapter weights]
    E --> F[Convert to GGUF]
    F --> G[Load in Ollama]
    G --> H[Test with RAG-404]

    style D fill:#2d6,stroke:#183,color:#fff
    style H fill:#26d,stroke:#139,color:#fff
```

---

## Prerequisites

Install the fine-tuning dependencies (separate from RAG-404's main requirements):

Install PyTorch with CUDA support:
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

Install Hugging Face and QLoRA libraries:
```bash
pip install transformers peft datasets accelerate bitsandbytes trl
```

Verify GPU is accessible:
```bash
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

---

## Step 1: Prepare Your Dataset

Fine-tuning requires instruction-style examples. Each example is a prompt–response pair showing the model how you want it to behave.

### Format

```json
{
  "instruction": "What was the court's ruling on the defendant's motion to dismiss?",
  "input": "[Optional: paste a short excerpt from the document]",
  "output": "The court denied the motion to dismiss, finding that the plaintiff had sufficiently alleged..."
}
```

### Generating Examples from Your Documents

You can use the RAG-404 pipeline itself to bootstrap training data. After ingesting your documents, ask questions and save the good answers as training examples. Aim for 50–500 examples.

Save your dataset as `data/training/dataset.json`:

```json
[
  {
    "instruction": "Summarize the key findings of this case.",
    "input": "",
    "output": "The court found in favour of the plaintiff on all three counts..."
  },
  {
    "instruction": "Who are the parties in this case?",
    "input": "",
    "output": "Plaintiff: Acme Corp. Defendant: John Smith. Third party:..."
  }
]
```

---

## Step 2: Download Base Model Weights

Ollama uses GGUF files for inference but fine-tuning requires the original float16 weights from Hugging Face.

Download Mistral 7B Instruct:
```bash
pip install huggingface_hub
python -c "
from huggingface_hub import snapshot_download
snapshot_download(
    repo_id='mistralai/Mistral-7B-Instruct-v0.2',
    local_dir='models/mistral-base',
    ignore_patterns=['*.bin']  # Use safetensors format
)
"
```

> You will need a free [Hugging Face account](https://huggingface.co/join) and to accept the model license at [mistralai/Mistral-7B-Instruct-v0.2](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.2).

---

## Step 3: Fine-Tune with QLoRA

Save the following as `scripts/fine_tune.py`:

```python
"""
QLoRA fine-tuning script for domain adaptation.

Adapts a base model to a custom instruction dataset using
4-bit quantization and Low-Rank Adaptation (LoRA).

Run with:
    python scripts/fine_tune.py
"""

import json
from pathlib import Path

import torch
from datasets import Dataset
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TrainingArguments,
)
from trl import SFTTrainer


BASE_MODEL = "models/mistral-base"
DATASET_PATH = "data/training/dataset.json"
OUTPUT_DIR = "models/fine-tuned"


def format_prompt(example: dict) -> str:
    """
    Format an instruction example into a Mistral instruction prompt.

    Args:
        example: Dict with instruction, input, and output keys.

    Returns:
        Formatted prompt string.
    """
    if example.get("input"):
        return (
            f"[INST] {example['instruction']}\n\n{example['input']} [/INST] "
            f"{example['output']}"
        )
    return f"[INST] {example['instruction']} [/INST] {example['output']}"


def main() -> None:
    """
    Run QLoRA fine-tuning on the domain dataset.
    """
    # Load dataset
    with open(DATASET_PATH) as f:
        raw = json.load(f)
    dataset = Dataset.from_list([{"text": format_prompt(ex)} for ex in raw])

    # 4-bit quantization config
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
    )

    # Load model
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        quantization_config=bnb_config,
        device_map="auto",
    )
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)
    tokenizer.pad_token = tokenizer.eos_token

    model = prepare_model_for_kbit_training(model)

    # LoRA config — targets attention layers only
    lora_config = LoraConfig(
        r=16,
        lora_alpha=32,
        target_modules=["q_proj", "v_proj"],
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
    )
    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()

    # Training
    trainer = SFTTrainer(
        model=model,
        train_dataset=dataset,
        dataset_text_field="text",
        max_seq_length=2048,
        args=TrainingArguments(
            output_dir=OUTPUT_DIR,
            num_train_epochs=3,
            per_device_train_batch_size=2,
            gradient_accumulation_steps=4,
            warmup_steps=10,
            learning_rate=2e-4,
            fp16=True,
            logging_steps=10,
            save_strategy="epoch",
            report_to="none",
        ),
    )
    trainer.train()
    trainer.save_model(OUTPUT_DIR)
    print(f"Fine-tuned model saved to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
```

Run the fine-tuning (expect 30–90 minutes on an RTX 3070 Ti for 100 examples):
```bash
python scripts/fine_tune.py
```

---

## Step 4: Convert to GGUF

After training, merge the LoRA adapter weights into the base model and convert to GGUF for use with Ollama or llama.cpp.

Merge adapter weights:
```bash
python -c "
from peft import AutoPeftModelForCausalLM
import torch

model = AutoPeftModelForCausalLM.from_pretrained(
    'models/fine-tuned',
    torch_dtype=torch.float16,
)
merged = model.merge_and_unload()
merged.save_pretrained('models/fine-tuned-merged')
print('Merged model saved.')
"
```

Clone llama.cpp to convert to GGUF:
```bash
git clone https://github.com/ggerganov/llama.cpp.git /tmp/llama.cpp
cd /tmp/llama.cpp && pip install -r requirements.txt
```

Convert to GGUF:
```bash
python /tmp/llama.cpp/convert_hf_to_gguf.py \
    models/fine-tuned-merged \
    --outfile models/mistral-legal-ft.Q4_K_M.gguf \
    --outtype q4_k_m
```

---

## Step 5: Load in RAG-404

### Option A: Via Ollama

Create a Modelfile:
```bash
cat > /tmp/Modelfile << 'EOF'
FROM /mnt/d/GitHub/rag-404/models/mistral-legal-ft.Q4_K_M.gguf
PARAMETER temperature 0.7
SYSTEM "You are a legal research assistant specialising in case analysis."
EOF
ollama create mistral-legal-ft -f /tmp/Modelfile
```

Then select `mistral-legal-ft` from the model dropdown in the app.

### Option B: Direct via llama.cpp

Update `config/model_config.yaml`:

```yaml
backend: "llama_cpp"
llama_cpp:
  default_model: "models/mistral-legal-ft.Q4_K_M.gguf"
```

---

## Step 6: Evaluate

Compare the fine-tuned model against the base model on your domain questions. Use the same test questions against both models and assess which gives better answers.

For systematic evaluation, see the **LLM-as-a-judge** evaluation pipeline in `docs/evaluation.md` (`scripts/eval_legal.py` and `scripts/eval_medical.py`), which scores responses without needing ground truth labels — ideal for legal and medical documents where there is no single correct answer.

---

## Tips

| Tip | Details |
|-----|---------|
| Start small | 50 high-quality examples beat 500 mediocre ones |
| Use diverse questions | Cover all document types you'll encounter |
| Keep temperature low | 0.1–0.3 for legal/medical tasks (factual, not creative) |
| Test before deploying | Always verify on held-out examples before replacing the base model |
| Version your datasets | Save `dataset_v1.json`, `dataset_v2.json` — you'll iterate |

---

## References

- [QLoRA: Efficient Finetuning of Quantized LLMs](https://arxiv.org/abs/2305.14314) — Dettmers et al., 2023
- [Hugging Face PEFT library](https://huggingface.co/docs/peft/index) — official documentation
- [TRL: Transformer Reinforcement Learning](https://huggingface.co/docs/trl/index) — SFTTrainer documentation
- [llama.cpp GGUF conversion](https://github.com/ggerganov/llama.cpp/blob/master/docs/gguf.md) — official guide
- [Mistral 7B Instruct on Hugging Face](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.2) — base model
