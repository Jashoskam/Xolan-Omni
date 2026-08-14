"""
Project Xolan - System Configuration & Environment Settings
"""
import os
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

MEMORY_DB_PATH = os.getenv("XOLAN_MEMORY_DB", str(DATA_DIR / "memory.db"))
TASKS_DB_PATH = os.getenv("XOLAN_TASKS_DB", str(DATA_DIR / "tasks.db"))

# API Keys & Model Providers
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")

DEFAULT_MODEL = os.getenv("XOLAN_DEFAULT_MODEL", "xolan:2b")
ROUTER_MODEL = os.getenv("XOLAN_ROUTER_MODEL", "xolan:2b")
USE_OLLAMA_BY_DEFAULT = True

# Audio & Streaming Parameters
SAMPLE_RATE = 16000  # 16kHz audio for standard VAD & Whisper
FRAME_DURATION_MS = 20  # 20ms audio frame chunks
FRAME_SIZE = int(SAMPLE_RATE * (FRAME_DURATION_MS / 1000))  # 320 samples per frame
VAD_SILENCE_THRESHOLD_MS = 400  # 400ms silence to consider speech ended
SMART_VAD_GRAMMAR_CHECK = True  # Enable semantic turn detection

# Sub-Sentence Token Streaming Delimiters
STREAM_PUNCTUATION_DELIMITERS = [". ", "? ", "! ", ", ", "\n", "; "]
MIN_STREAM_WORD_COUNT = 3  # Start TTS audio streaming after 3 words buffered

# Safeguards
ENABLE_PROCESS_ISOLATION = True  # Multiprocessing for GIL bypass
ENABLE_AEC3 = True  # Acoustic Echo Cancellation
