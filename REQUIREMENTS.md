# Requirements Specification - Project Xolan

This document specifies the hardware, operating system, system binaries, Python environment, and library dependencies required to deploy and run **Project Xolan**.

---

## 💻 Hardware & Operating System Requirements

| Metric | Minimum Requirement | Recommended Specification |
| :--- | :--- | :--- |
| **Processor** | Apple Silicon (M1 / M2 / M3 / M4) or Intel x86_64 | Apple Silicon M1 (8 Cores) or higher |
| **RAM** | 8 GB Unified Memory | 8 GB Unified Memory or higher |
| **Storage** | 5 GB available disk space | 10 GB available disk space |
| **Operating System** | macOS 12+ / Linux (Ubuntu 22.04+) | macOS 14+ (Sonoma) / macOS 15+ |
| **Audio Hardware** | Microphone Input & Speaker Output | Built-in MacBook Mic & Speakers or USB Headset |

---

## 🛠️ System Software Dependencies

The following system tools must be installed on your machine prior to launching Project Xolan:

### 1. Python 3.10 or Higher
- Python 3.10+ with `venv` module support.
- Check version:
  ```bash
  python3 --version
  ```

### 2. Ollama (Local Large Language Model Server)
- Ollama is used for local offline LLM reasoning (`qwen2.5:3b`).
- Installation:
  ```bash
  brew install ollama
  ```
- Pull the required model:
  ```bash
  ollama pull qwen2.5:3b
  ```

### 3. Native Audio Player (`afplay` / `ffmpeg`)
- **macOS:** Pre-installed natively via `/usr/bin/afplay`.
- **Linux:** Install `ffmpeg` / `mpv` for audio buffer playback:
  ```bash
  sudo apt-get install ffmpeg mpv
  ```

---

## 📦 Python Dependencies (`requirements.txt`)

Project Xolan uses the following core Python libraries (managed via virtual environment):

```text
fastapi>=0.100.0
uvicorn>=0.22.0
pydantic>=2.0.0
requests>=2.31.0
edge-tts>=7.2.0
sounddevice>=0.5.0
numpy>=1.24.0
pydub>=0.25.0
```

### Installation Command:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
