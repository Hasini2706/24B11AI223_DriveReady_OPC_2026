# 24B11AI223_DriveReady_OPC_2026

Repository for the **DriveReady OPC 2026 — Agentic AI** track, featuring hands-on implementations of Large Language Model (LLM) pipelines, prompt engineering, safe evaluation harnesses, and autonomous agent architectures.

---

## 📁 Repository Structure

```text
24B11AI223_DriveReady_OPC_2026/
├── Day-1/
│   ├── task.py
│   └── README.md
├── Day-2/
│   ├── task.py
│   └── README.md
├── Day-3/
│   ├── task.py
│   ├── test.csv
│   └── README.md
├── Day-4/
│   ├── task.py
│   └── README.md
├── Day-5/
│   ├── task.py
│   └── README.md
├── Day-6/
│   ├── task.py
│   ├── workflow_graph.png
│   └── README.md
├── Day-7/
│   ├── TravelAgent/
│   │   ├── app.py
│   │   ├── graph.py
│   │   ├── tools.py
│   │   ├── requirements.txt
│   │   └── tests/
│   └── README.md
├── Day-8/
│   ├── TravelMate/
│   │   ├── main.py
│   │   ├── team.py
│   │   ├── agents.py
│   │   ├── tools.py
│   │   └── requirements.txt
│   └── README.md
└── Day-9/
    ├── TravelMate/
    │   ├── main.py
    │   ├── team.py
    │   ├── agents.py
    │   ├── tools.py
    │   └── requirements.txt
    └── README.md
```

---

## 🚀 Daily Breakdown & Milestones

| Day | Module / Focus | Key Concepts & Tools | Documentation |
| :---: | :--- | :--- | :---: |
| **Day 1** | **LLM Foundations & Prompt Guard** | • Inference with `ChatGroq` (`openai/gpt-oss-120b`)<br>• System persona and operational constraints<br>• Prompt injection detection via `meta-llama/llama-prompt-guard-2-22m` | [Day-1 README](Day-1/README.md) |
| **Day 2** | **Dynamic Prompts & Structured Chat** | • Dynamic context injection (catalog & pricing via JSON)<br>• Tool logging decorators (`@log_call`)<br>• Sliding window multi-turn memory (`MAX_TURNS`)<br>• Few-shot intent classification (`order`, `question`, `complaint`)<br>• Strict structured JSON order extraction | [Day-2 README](Day-2/README.md) |
| **Day 3** | **LCEL, Evaluation Harness & Travel Agent** | • Google GenAI (`ChatGoogleGenerativeAI` with `gemini-3.8-flash`)<br>• CityExpress Bus Travels assistant (bus availability, distance, fares & seat booking)<br>• Modern LCEL (`prompt \| llm \| parser`) & memory via `MessagesPlaceholder("history")`<br>• Automated regression test suite (`run_tests` with assertion CSV)<br>• Agent foundations with `create_agent` | [Day-3 README](Day-3/README.md) |
| **Day 4** | **Autonomous Agent & Google Sheets Tools** | • `ChatGroq` (`openai/gpt-oss-20b`) autonomous agent (`TravelMate`)<br>• Custom tool calling (`search_buses`, `log_booking`)<br>• Pydantic schema validation (`Booking`)<br>• Live external database integration with Google Sheets via `gspread`<br>• Explicit confirmation guardrails & inventory state tracking | [Day-4 README](Day-4/README.md) |
| **Day 5** | **RAG Agent, ChromaDB & Threaded Memory** | • Semantic vector store using ChromaDB with `all-MiniLM-L6-v2` embeddings<br>• RAG tool `search_travelmate_faq` for grounded business knowledge<br>• Multi-session user memory via `langgraph.checkpoint.memory.InMemorySaver`<br>• Refusal guardrails on out-of-scope queries (hallucination defense)<br>• Automated 14-test retrieval and refusal QA evaluation suite | [Day-5 README](Day-5/README.md) |
| **Day 6** | **LangGraph Orchestration & Multi-Agent Routing** | • Hierarchical multi-agent StateGraph workflow<br>• Pydantic intent classification (`search`, `book`, `other`)<br>• Specialized sub-agents (`search_agent`, `booking_agent`, `other_node`)<br>• Conditional branch routing & node state transitions<br>• Graph streaming execution (`graph.stream`) & evaluation | [Day-6 README](Day-6/README.md) |
| **Day 7** | **Human-in-the-Loop (HITL) Workflows** | • LangGraph human authorization via `interrupt()` & `Command(resume)`<br>• Structured booking extraction with `qwen/qwen3.8-27b`<br>• Interactive CLI runtime for agent review & approval<br>• Conditional persistence to CSV (`data/bookings.csv`) or decline<br>• Unit test suite for package pricing & storage logic | [Day-7 README](Day-7/README.md) |
| **Day 8** | **Supervisor Multi-Agent Team** | • Hub-and-spoke LangGraph supervisor routing (`TravelMateState`)<br>• Structured `Decision` routing to `search`, `booking`, and `support` agents<br>• Code-level loop prevention via `done` state tracking & `recursion_limit`<br>• Confirmation-gated CSV booking persistence (`log_booking`)<br>• Interactive CLI with file/console execution logging (`team.log`) | [Day-8 README](Day-8/README.md) |
| **Day 9** | **Full TravelMate System (Telegram + HITL + Sheets + Gmail)** | • End-to-end async **Telegram Bot** (`python-telegram-bot`) powered by `openai/gpt-oss-20b`<br>• Multi-turn `InMemorySaver` state + LangGraph `interrupt()` / `Command(resume)`<br>• Owner **Approve / Decline** inline buttons with duplicate-click protection<br>• Live **Google Sheets** persistence (`gspread`) & **Gmail SMTP** owner alerts | [Day-9 README](Day-9/README.md) |

---

## 🛠️ Prerequisites & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/Hasini2706/24B11AI223_DriveReady_OPC_2026.git
cd 24B11AI223_DriveReady_OPC_2026
```

### 2. Install Dependencies
```bash
pip install langchain langchain-core langchain_groq groq langchain-google-genai openai
```

### 3. Configure API Keys
Set up your environment variables for Groq and Google GenAI:

- **Windows (PowerShell)**:
  ```powershell
  $env:GROQ_API_KEY="your-groq-api-key"
  $env:GOOGLE_API_KEY="your-google-api-key"
  ```
- **Linux / macOS**:
  ```bash
  export GROQ_API_KEY="your-groq-api-key"
  export GOOGLE_API_KEY="your-google-api-key"
  ```

---

## 🏃 Running the Tasks

- **Day 1**:
  ```bash
  python Day-1/task.py
  ```
- **Day 2**:
  ```bash
  python Day-2/task.py
  ```
- **Day 3**:
  ```bash
  python Day-3/task.py
  ```
- **Day 4**:
  ```bash
  python Day-4/task.py
  ```
- **Day 5**:
  ```bash
  python Day-5/task.py
  ```
- **Day 6**:
  ```bash
  python Day-6/task.py
  ```
- **Day 7**:
  ```bash
  cd Day-7/TravelAgent
  python app.py
  ```
- **Day 8**:
  ```bash
  cd Day-8/TravelMate
  python main.py
  ```
- **Day 9**:
  ```bash
  cd Day-9/TravelMate
  python main.py
  ```

---

## 👤 Author
- **Roll Number**: 24B11AI223
- **Track**: DriveReady OPC 2026 (Agentic AI)
