# ⚡ Multi-Agent Code Generator

A production-ready Python application that autonomously generates, executes, and validates code using a **multi-agent architecture**. Three specialized AI agents collaborate in a LangGraph workflow, with support for concurrent batch processing, 10 programming languages, and a real-time Streamlit dashboard.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![LangGraph](https://img.shields.io/badge/LangGraph-0.1+-orange)
![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-red?logo=streamlit)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 🧠 How It Works

The system orchestrates three agents in a **Re-Act (Reason → Act → Observe)** loop, iterating until the code passes review or reaches the configured retry limit.

```
User Task
    │
    ├─► Sequential Mode ──────────────────────────────────┐
    │                                                      │
    └─► Concurrent Mode → Priority Queue → 4 Workers ─────┤
                                                           │
                                              ┌────────────▼────────────┐
                                              │     Iteration Loop       │
                                              │                          │
                                              │  Planner → Coder →      │
                                              │  Executor → Reviewer     │
                                              │       │          │       │
                                              │     PASS        FAIL     │
                                              │       │          │       │
                                              │    Result     Retry      │
                                              └──────────────────────────┘
```

### Agents

| Agent | Role | Strategy |
|-------|------|----------|
| **Planner** | Breaks task into 4–5 actionable steps | Re-Act loop with optional Tavily doc search |
| **Coder** | Generates complete, runnable code | Re-Act loop; adapts if given previous error feedback |
| **Reviewer** | Validates code quality and correctness | Checks function definition, test output, runtime errors; returns PASS/FAIL with feedback |

---

## ✨ Features

- **Multi-Agent Re-Act Loop** — each agent reasons, acts, and observes before producing output
- **Concurrent Batch Processing** — up to 4 tasks processed simultaneously via `asyncio` worker pool (~4× faster than sequential)
- **Priority Queue** — tasks queued with Low / Medium / High / Urgent priority levels
- **Docker Sandbox** — code executed in isolated containers with memory and timeout limits; falls back to local subprocess if Docker is unavailable
- **10 Language Support** — Python, JavaScript, TypeScript, Java, Go, Rust, C#, Ruby, PHP, Kotlin
- **Iterative Refinement** — auto-retry with error feedback for up to 5 iterations
- **Tavily Search Integration** — agents optionally search for relevant documentation before generating code
- **Streamlit Dashboard** — real-time queue monitoring, code download, iteration history

---

## 🗂️ Project Structure

```
.
├── app.py                    # Streamlit web interface
├── main.py                   # CLI entry point
├── config.py                 # All configuration and Language enum
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env                      # API keys and runtime config (never commit)
│
├── agents/
│   ├── planner.py            # Planner agent (Re-Act)
│   ├── coder.py              # Coder agent (Re-Act)
│   ├── reviewer.py           # Reviewer agent
│   └── tools.py              # Tavily search + error debugger tools
│
├── workflow/
│   ├── graph.py              # LangGraph StateGraph + ConcurrentWorkflowManager
│   └── state.py              # WorkflowState TypedDict schema
│
├── execution/
│   └── docker_sandbox.py     # MultiLanguageExecutor (Docker + local fallback)
│
└── utils/
    ├── llm.py                # HuggingFace Inference API client
    ├── task_queue.py         # Async priority task queue
    └── logger.py             # Logging configuration
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- [HuggingFace account](https://huggingface.co/settings/tokens) with Inference API access
- Docker Desktop (optional — for sandboxed code execution)
- [Tavily API key](https://app.tavily.com) (optional — for documentation search)

### 1. Clone and install

```bash
git clone https://github.com/your-username/agent-swarm.git
cd agent-swarm
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env .env.local   # or just edit .env directly
```

Edit `.env`:

```env
HF_API_KEY=hf_your_key_here
TAVILY_API_KEY=tvly_your_key_here   # optional
LLM_MODEL=meta-llama/Meta-Llama-3-8B-Instruct
```

> **Important:** `meta-llama/Meta-Llama-3-8B-Instruct` is a gated model. You must [request access](https://huggingface.co/meta-llama/Meta-Llama-3-8B-Instruct) on HuggingFace before your key will work with it. While waiting for approval, `HuggingFaceH4/zephyr-7b-beta` is a good non-gated alternative.

### 3. Run

```bash
# Web interface (recommended)
streamlit run app.py

# CLI
python main.py
```

Open [http://localhost:8501](http://localhost:8501)

---

## 🐳 Docker Deployment

```bash
# Build and start
docker-compose up --build

# Run in background
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

The app will be available at [http://localhost:8501](http://localhost:8501).

> **Note:** The `docker-compose.yml` mounts `/var/run/docker.sock` so the app can spin up language-specific sandbox containers (Docker-in-Docker). If you don't want this, remove that volume mount — the app will fall back to local subprocess execution automatically.

---

## 📖 Usage

### Sequential Mode (single task)

1. Select a language and task from the sidebar
2. Type or choose a task description
3. Set max iterations (1–5)
4. Click **Generate Code**
5. View results across the **Code / Plan / Review / History** tabs
6. Download the generated file

### Concurrent Mode (batch processing)

**Single task:**
1. Enter a task and priority level
2. Click **Submit Task (Concurrent)**
3. Monitor progress in the **Queue Monitor** tab
4. View the result in the **Results** tab once complete

**Batch submission:**
```json
[
  { "name": "Prime Checker",    "content": "Write a function to check if a number is prime",       "priority": 1 },
  { "name": "Palindrome Check", "content": "Write a function to check if a string is a palindrome", "priority": 0 },
  { "name": "Fibonacci",        "content": "Generate the first N Fibonacci numbers",                "priority": 0 }
]
```
Paste into the **Batch Submit** tab and click **Submit Batch** — all tasks process in parallel.

---

## ⚙️ Configuration Reference

All settings can be overridden via `.env` or environment variables.

| Variable | Default | Description |
|----------|---------|-------------|
| `HF_API_KEY` | — | HuggingFace Inference API key (required) |
| `TAVILY_API_KEY` | — | Tavily search key (optional) |
| `LLM_MODEL` | `meta-llama/Meta-Llama-3-8B-Instruct` | HuggingFace model ID |
| `LLM_TEMPERATURE` | `0.3` | Generation temperature (0.0–1.0) |
| `LLM_MAX_TOKENS` | `1024` | Max tokens per LLM response |
| `MAX_ITERATIONS` | `3` | Max retry iterations per task |
| `MAX_CONCURRENT_TASKS` | `4` | Parallel worker count |
| `WORKER_POOL_SIZE` | `4` | Async worker pool size |
| `DOCKER_TIMEOUT` | `30` | Code execution timeout (seconds) |
| `DOCKER_MEMORY_LIMIT` | `512m` | Container memory limit |
| `DEFAULT_LANGUAGE` | `PYTHON` | Default code language |
| `LOG_LEVEL` | `INFO` | Logging verbosity |

---

## 🌍 Supported Languages

| Language | Executor | Docker Image |
|----------|----------|--------------|
| Python | `python` | `python:3.11-slim` |
| JavaScript | `node` | `node:18-slim` |
| TypeScript | `ts-node` | `node:18-slim` |
| Java | `javac` + `java` | `openjdk:17-slim` |
| Go | `go run` | `golang:1.21-alpine` |
| Rust | `rustc` | `rust:latest` |
| C# | `dotnet run` | `mcr.microsoft.com/dotnet/sdk:7.0` |
| Ruby | `ruby` | `ruby:3.2-slim` |
| PHP | `php` | `php:8.2-cli` |
| Kotlin | `kotlinc -script` | `openjdk:17-slim` |

---

## 📊 Performance

| Scenario | Time | Notes |
|----------|------|-------|
| 1 task (sequential) | ~15–20s | Single agent pipeline |
| 4 tasks (concurrent) | ~15–20s | ~4× speedup vs sequential |
| Batch of 10 tasks | ~35–45s | Processed across 4 workers |

---

## 🔐 Security

- API keys stored in `.env` — never committed to version control (`.gitignore` excludes it)
- Code execution runs in isolated Docker containers with memory and CPU limits
- `DOCKER_TIMEOUT` prevents infinite loops in generated code
- The `.env` file in this repo is a **template** — replace placeholder values before use

---

## 🛠️ Troubleshooting

**`model_not_supported` from HuggingFace**
The HuggingFace Inference Router requires a paid Pro subscription for most models, or gated model approval. Try a non-gated model like `HuggingFaceH4/zephyr-7b-beta`, or use the API key diagnostic:
```python
python -c "
from dotenv import load_dotenv; import os, requests; load_dotenv()
r = requests.post('https://router.huggingface.co/v1/chat/completions',
    headers={'Authorization': f'Bearer {os.getenv(\"HF_API_KEY\")}'},
    json={'model': 'HuggingFaceH4/zephyr-7b-beta', 'messages': [{'role':'user','content':'hi'}], 'max_tokens': 10})
print(r.status_code, r.json())
"
```

**Docker not found on Windows**
Start Docker Desktop before running the app. The system will automatically fall back to local subprocess execution if Docker is unavailable — no functionality is lost.

**Tavily DNS errors**
Tavily search is optional. If `TAVILY_API_KEY` is not set or the host is unreachable, agents skip the search step and generate code without documentation context.

**Tasks stuck in "Processing"**
Check logs for errors, then restart the app. Each Streamlit session creates a fresh worker pool.

---

## 📦 Dependencies

| Package | Purpose |
|---------|---------|
| `langgraph` | Agent workflow orchestration |
| `langchain` | LLM tooling primitives |
| `streamlit` | Web interface |
| `requests` | HTTP client for HuggingFace API |
| `docker` | Docker SDK for sandbox execution |
| `tavily-python` | Documentation search |
| `huggingface-hub` | HuggingFace utilities |
| `python-dotenv` | `.env` file loading |

---

## 🗺️ Roadmap

- [ ] Support additional LLM providers (OpenAI, Anthropic, Ollama)
- [ ] Persistent result storage (SQLite / PostgreSQL)
- [ ] REST API endpoint for programmatic access
- [ ] Unit and integration test suite
- [ ] Advanced analytics dashboard
- [ ] Custom agent creation via UI

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m 'Add my feature'`
4. Push and open a Pull Request

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

*Built with [LangGraph](https://github.com/langchain-ai/langgraph) · [Streamlit](https://streamlit.io) · [HuggingFace](https://huggingface.co)*
