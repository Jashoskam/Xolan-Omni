# Deployment & Quickstart Guide - Project Xolan

This guide provides step-by-step instructions for setting up and running **Project Xolan** after downloading or cloning the repository from GitHub.

---

## 🚀 Quickstart Deployment (5 Minutes)

### Step 1: Clone the Repository
```bash
git clone https://github.com/your-username/project-xolan.git
cd project-xolan
```

---

### Step 2: Set Up Python Virtual Environment
Create and activate an isolated Python virtual environment:

```bash
# Create venv
python3 -m venv venv

# Activate venv (macOS/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

### Step 3: Install & Start Ollama (Local Brain)
Ensure Ollama is running and pull the local `qwen2.5:3b` brain model:

```bash
# Start Ollama service (if not already running)
ollama serve &

# Pull the high-performance 2.0GB model
ollama pull qwen2.5:3b

# Optional: Build custom fine-tuned 'xolan:3b' model
python3 xolan/finetune/train_lora.py
```

---

### Step 4: Launch Project Xolan

#### Option A: Launch Interactive Voice & Agent Terminal (CLI Mode)
To talk to Xolan directly via text/voice streaming:

```bash
./venv/bin/python3 main.py --cli
```

Inside the CLI terminal:
* Type any prompt to converse with Xolan.
* Type `/memory` to inspect long-term vector facts.
* Type `/tasks` to monitor active background worker tasks.
* Type `/quit` to exit cleanly.

#### Option B: Launch FastAPI REST & WebSocket Master Server
To run Xolan as a unified single-LLM backend service:

```bash
./venv/bin/python3 main.py --host 0.0.0.0 --port 8888
```

* **Web Voice & Agent Dashboard:** `http://localhost:8888`
* **OpenAI-Compatible REST API:** `http://localhost:8888/v1/chat/completions`
* **Real-Time Streaming WebSocket:** `ws://localhost:8888/v1/realtime`
* **Interactive API Docs:** `http://localhost:8888/docs`

---

## 🔧 Environment Configuration (`.env`)

You can create an optional `.env` file in the root directory to customize behavior:

```env
# Project Xolan Environment Settings
XOLAN_DEFAULT_MODEL=llama3.2:1b
OLLAMA_HOST=http://localhost:11434

# Optional External API Keys (Fallback / Heavy Sub-Task Delegation)
OPENAI_API_KEY=your_openai_key_here
ANTHROPIC_API_KEY=your_anthropic_key_here

# Database Paths
XOLAN_MEMORY_DB=data/memory.db
XOLAN_TASKS_DB=data/tasks.db
```

---

## 🧪 Verification & Testing

Run the automated test suite to ensure all memory, routing, and token streaming systems are functional:

```bash
./venv/bin/python3 -m unittest discover -s tests -p "test_*.py"
```

Expected output:
```text
.....
----------------------------------------------------------------------
Ran 5 tests in 1.2s

OK
```

---

## 🛠️ Troubleshooting

| Issue | Root Cause | Solution |
| :--- | :--- | :--- |
| `Connection refused on http://localhost:11434` | Ollama service is not running | Run `ollama serve` in a terminal window. |
| `ImportError: cannot import name ...` | Package installed outside virtual environment | Ensure you ran `source venv/bin/activate` or use `./venv/bin/python3`. |
| `No sound output` | macOS `afplay` permission issue | Test `afplay /System/Library/Sounds/Glass.aiff` to confirm speaker output. |
