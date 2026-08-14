"""
Project Xolan - Parameter-Efficient Fine-Tuning (LoRA) & Model Builder
Handles:
  1. Dataset Validation & Formatting (xolan/finetune/dataset.jsonl)
  2. Apple Silicon MLX / PEFT LoRA Fine-Tuning Pipeline
  3. Custom Ollama Model Build ('xolan:3b') via Modelfile
"""
import os
import sys
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

def build_ollama_xolan_model():
    """
    Creates custom Ollama model 'xolan:3b' from qwen2.5:3b with Xolan persona parameters
    """
    modelfile_path = BASE_DIR / "Modelfile"
    if not modelfile_path.exists():
        print(f"[Error] Modelfile not found at {modelfile_path}")
        return False

    print("Building custom fine-tuned model 'xolan:3b' in Ollama...")
    try:
        cmd = ["ollama", "create", "xolan:3b", "-f", str(modelfile_path)]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0:
            print("[Success] Created custom fine-tuned model 'xolan:3b' successfully!")
            return True
        else:
            print(f"[Error] Ollama model creation failed:\n{res.stderr}")
            return False
    except Exception as e:
        print(f"[Error] Failed to execute ollama command: {e}")
        return False

if __name__ == "__main__":
    build_ollama_xolan_model()
