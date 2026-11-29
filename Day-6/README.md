# Day 6: Multi-Agent Orchestration, StateGraph & Intent Routing with LangGraph

## 📌 Overview
Day 6 advances the **TravelMate** architecture into a modular, multi-agent orchestration workflow built on **LangGraph**. Instead of relying on a single monolithic agent, this module implements a **Hierarchical StateGraph** pattern: an intent-classifier router evaluates incoming customer queries and dynamically routes execution to specialized sub-agents (**Search Agent** or **Booking Agent**) or direct greeting handlers, enforcing separation of concerns and deterministic execution paths.

---

## 📂 Files
- [`task.py`](task.py): Complete implementation featuring `StateGraph`, Pydantic intent classification, specialized sub-agents with scoped tools, conditional branch routing, streaming graph execution, and batch evaluation.
- [`workflow_graph.png`](workflow_graph.png): Generated LangGraph execution workflow diagram rendered by `graph.get_graph().draw_mermaid_png()`.

---

## 🎯 Key Concepts & Implementation

### 1. Centralized Workflow State (`TravelMateState`)
- Defines the unified state schema across all graph nodes using `TypedDict`:
  ```python
  class TravelMateState(TypedDict):
      message: str
      intent: str
      reply: str
  ```
- Keeps the communication interface clean and stateless between nodes while allowing each node to update its designated field.

### 2. Structured Intent Classification (`TravelIntent`)
- Enforces typed classification using Pydantic and `ChatGroq`:
  ```python
  class TravelIntent(BaseModel):
      intent: Literal["search", "book", "other"] = Field(
          description=(
              "search = customer wants to find buses, routes, timings or fares; "
              "book = customer wants to reserve bus seats; "
              "other = greetings or unrelated messages"
          )
      )
  ```
- **Greeting Pre-Filter**: Fast heuristic check for common greeting phrases (`"hello"`, `"hi"`, `"good morning"`) to save LLM tokens and route instantly to `"other"`.

### 3. Specialized Sub-Agents
Rather than granting all tools to a single agent, Day 6 segregates capabilities into scoped sub-agents:
- **Search Agent (`search_agent`)**:
  - **Prompt**: `SEARCH_PROMPT`
  - **Tools**: `[search_buses]`
  - **Responsibility**: Queries available routes, timings, distances, and fares. Explicitly prevented from booking.
- **Booking Agent (`booking_agent`)**:
  - **Prompt**: `BOOKING_PROMPT`
  - **Tools**: `[search_buses, log_booking]`
  - **Responsibility**: Validates bus details, collects passenger information, calculates total fare, and requires explicit user confirmation before invoking `log_booking`.
- **Greeting / Fallback Handler (`other_node`)**:
  - Direct deterministic response without LLM agent invocation for friendly customer onboarding.

### 4. LangGraph `StateGraph` & Conditional Edges
- Graph nodes and edges constructed with `langgraph.graph.StateGraph`:
  ```python
  builder = StateGraph(TravelMateState)

  builder.add_node("classify", classify)
  builder.add_node("search", search_node)
  builder.add_node("book", booking_node)
  builder.add_node("other", other_node)

  builder.add_edge(START, "classify")
  builder.add_conditional_edges(
      "classify",
      route,
      {
          "search": "search",
          "book": "book",
          "other": "other"
      }
  )
  builder.add_edge("search", END)
  builder.add_edge("book", END)
  builder.add_edge("other", END)

  graph = builder.compile()
  ```

### 5. Streaming Execution & Evaluation
- **Node Streaming**: Tracks step-by-step state transitions using `graph.stream({"message": msg}, stream_mode="updates")`.
- **Batch Test Queries**: Validates multi-intent scenarios:
  - Route query $\rightarrow$ routes to `search`
  - Booking request $\rightarrow$ routes to `book`
  - Greeting $\rightarrow$ routes to `other`

---

## 🔄 LangGraph Architecture & Routing Flow

### Generated Workflow Diagram (`draw_mermaid_png`)
<p align="center">
  <img src="workflow_graph.png" alt="TravelMate LangGraph Workflow" width="400"/>
</p>

### Flow Logic
```mermaid
flowchart TD
    START([START]) --> ClassifyNode[Node: classify]
    
    ClassifyNode -->|intent == 'search'| SearchNode[Node: search<br>Search Agent + search_buses]
    ClassifyNode -->|intent == 'book'| BookNode[Node: book<br>Booking Agent + search_buses & log_booking]
    ClassifyNode -->|intent == 'other'| OtherNode[Node: other<br>Greeting / Onboarding Response]
    
    SearchNode --> END([END])
    BookNode --> END
    OtherNode --> END

    style START fill:#4CAF50,stroke:#388E3C,color:#fff
    style END fill:#F44336,stroke:#D32F2F,color:#fff
    style ClassifyNode fill:#2196F3,stroke:#1976D2,color:#fff
    style SearchNode fill:#FF9800,stroke:#F57C00,color:#fff
    style BookNode fill:#9C27B0,stroke:#7B1FA2,color:#fff
    style OtherNode fill:#607D8B,stroke:#455A64,color:#fff
```

---

## 🚀 Setup & Execution

### Prerequisites
Install the required packages:
```bash
pip install langchain langchain-core langchain-groq langgraph pydantic
```

### Environment Variables
Set your Groq API key:
- **Windows (PowerShell)**:
  ```powershell
  $env:GROQ_API_KEY="your-groq-api-key"
  ```
- **Linux / macOS**:
  ```bash
  export GROQ_API_KEY="your-groq-api-key"
  ```

### Run the Script
```bash
python task.py
```
