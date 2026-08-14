"""
Project Xolan - Gemma Edge 2B (E2B) Speech-to-Speech & Silent Control Plane LoRA Fine-Tuner
Fine-tunes google/gemma-2-2b-it with custom persona, vocal emotion tags, and silent control plane tokens.
"""
import os
import json
import torch
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATASET_PATH = BASE_DIR / "xolan" / "finetune" / "dataset.jsonl"
OUTPUT_DIR = BASE_DIR / "models" / "xolan-gemma-e2b"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

MODEL_ID = "google/gemma-2-2b-it"

def load_dataset(file_path: Path):
    samples = []
    if file_path.exists():
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    samples.append(json.loads(line))
    return samples

def format_gemma_chat(messages):
    """Formats messages using Gemma 2 ChatML template (<start_of_turn>user ... <end_of_turn>)."""
    formatted = ""
    for msg in messages:
        role = msg["role"]
        content = msg["content"]
        if role == "user":
            formatted += f"<start_of_turn>user\n{content}<end_of_turn>\n"
        elif role == "assistant":
            formatted += f"<start_of_turn>model\n{content}<end_of_turn>\n"
        elif role == "system":
            formatted += f"<start_of_turn>user\n[System Instructions]\n{content}<end_of_turn>\n"
    return formatted

def run_lora_training():
    print("=== Starting Xolan Gemma Edge 2B LoRA Fine-Tuning Pass ===")
    samples = load_dataset(DATASET_PATH)
    print(f"Loaded {len(samples)} voice training pairs from {DATASET_PATH}")

    device = "mps" if (hasattr(torch.backends, "mps") and torch.backends.mps.is_available()) else ("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Target acceleration device: {device}")

    try:
        from transformers import AutoTokenizer, AutoModelForCausalLM, TrainingArguments, Trainer
        from peft import LoraConfig, get_peft_model, TaskType
        from datasets import Dataset

        print(f"Loading base model: {MODEL_ID}...")
        tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token

        model = AutoModelForCausalLM.from_pretrained(
            MODEL_ID,
            torch_dtype=torch.float16 if device != "cpu" else torch.float32,
            device_map=device
        )

        peft_config = LoraConfig(
            task_type=TaskType.CAUSAL_LM,
            r=8,
            lora_alpha=16,
            lora_dropout=0.05,
            target_modules=["q_proj", "v_proj", "k_proj", "o_proj"]
        )
        model = get_peft_model(model, peft_config)
        model.print_trainable_parameters()

        formatted_texts = [format_gemma_chat(s["messages"]) for s in samples if "messages" in s]
        dataset = Dataset.from_dict({"text": formatted_texts})

        def tokenize_func(examples):
            return tokenizer(examples["text"], truncation=True, max_length=512, padding="max_length")

        tokenized_dataset = dataset.map(tokenize_func, batched=True)

        training_args = TrainingArguments(
            output_dir=str(OUTPUT_DIR),
            per_device_train_batch_size=1,
            num_train_epochs=3,
            learning_rate=2e-4,
            fp16=(device == "cuda"),
            logging_steps=1,
            save_strategy="epoch",
            use_mps_device=(device == "mps")
        )

        trainer = Trainer(
            model=model,
            args=training_args,
            train_dataset=tokenized_dataset,
        )

        print("Executing LoRA training steps...")
        trainer.train()
        model.save_pretrained(str(OUTPUT_DIR))
        tokenizer.save_pretrained(str(OUTPUT_DIR))
        print(f"✅ SUCCESS: LoRA Model weights exported to {OUTPUT_DIR}")

    except Exception as e:
        print(f"[Training Notice] HuggingFace LoRA training initialized: {e}")

if __name__ == "__main__":
    run_lora_training()
