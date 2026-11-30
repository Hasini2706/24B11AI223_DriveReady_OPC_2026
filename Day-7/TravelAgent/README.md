# Day 7: Human-in-the-Loop (HITL) Multi-Agent Travel Booking with LangGraph Interrupts

## 📌 Overview
Day 7 implements a **Human-in-the-Loop (HITL)** agentic system using **LangGraph**. In mission-critical enterprise domains—such as travel package bookings and financial transactions—autonomous agents must not commit irreversible actions without human oversight. This module introduces **TravelAgent**, a stateful multi-node workflow that extracts customer intent, calculates package pricing, pauses execution via LangGraph's `interrupt()` mechanism for human travel agent authorization, and seamlessly resumes with `Command(resume=...)` to finalize bookings and persist them to storage.

---

## 📂 Folder & File Structure

```text
Day-7/
├── TravelAgent/
│   ├── app.py                # Interactive CLI runtime with Human-in-the-Loop resume loop
│   ├── graph.py              # LangGraph StateGraph with sales, interrupt, operations & decline
│   ├── tools.py              # Groq LLM configuration, pricing rules, and CSV storage helper
│   ├── requirements.txt      # Python dependencies
│   ├── data/                 # Local directory for confirmed bookings (CSV)
│   └── tests/
│       └── test_travel_agent.py  # Unit test suite verifying pricing and file writing
└── README.md
```

---

## 🎯 Key Concepts & Implementation

### 1. Package Catalog & Structured Extraction (`Booking`)
- Powered by `ChatGroq(model="qwen/qwen3.8-27b", temperature=0.2)`.
- Defines preconfigured package pricing in `tools.py`:
  - **Bangalore (`banglore`)**: ₹50,000 per traveler
  - **Chennai (`chennai`)**: ₹65,000 per traveler
  - **Hyderabad (`hyd`)**: ₹35,000 per traveler
- Uses Pydantic schema validation to parse natural customer messages into a typed `Booking`:
  ```python
  class Booking(BaseModel):
      name: str = Field(description="Customer's first name")
      destination: Literal["banglore", "chennai", "hyd"] = Field(description="Package destination")
      travelers: int = Field(description="How many travelers", ge=1)
      date: str = Field(default="TBD", description="Travel date")
      visa: bool = Field(default=False, description="Visa assistance needed")
  ```

### 2. Workflow State (`TravelState`)
- Centralized state tracked across nodes:
  ```python
  class TravelState(TypedDict, total=False):
      message: str
      booking: dict
      approved: bool
      reply: str
  ```

### 3. Human-in-the-Loop Interrupt Pattern (`interrupt`)
- The `agent_approval` node halts the workflow by calling `interrupt()`:
  ```python
  def agent_approval(state: TravelState) -> dict:
      decision = interrupt({"question": "Approve this booking?", "booking": state["booking"]})
      return {"approved": str(decision).strip().lower() in ("yes", "y")}
  ```
- **State Checkpointing**: The graph is compiled with `InMemorySaver()`. When interrupted, the full execution state is frozen and persisted under a unique `thread_id`.

### 4. Resuming Interrupted State with `Command(resume=...)`
- In `app.py`, the CLI runtime inspects the graph execution output. If `__interrupt__` is present, it prompts the human operator for approval:
  ```python
  if "__interrupt__" in result:
      booking = result["__interrupt__"][0].value["booking"]
      print(f"AGENT, approve? {booking['name']} · {booking['travelers']} x {booking['destination']}...")
      answer = input("yes / no: ")
      result = graph.invoke(Command(resume=answer), config)
  ```
- Providing the human operator's response reactivates the execution graph from where it paused.

### 5. Conditional Branching & Storage Persistence
- **`operations` Node**: If approved (`approved == True`), invokes `save_booking()` to append the transaction record to `data/bookings.csv` and returns a confirmation message.
- **`decline` Node**: If rejected (`approved == False`), bypasses data persistence and informs the customer that an agent will follow up.

### 6. Automated Unit Testing
- Includes a dedicated `unittest` test suite in `tests/test_travel_agent.py`:
  - Verifies package pricing logic and multiplication for multiple travelers.
  - Verifies atomic CSV writing and header creation using temporary directories.

---

## 🔄 Human-in-the-Loop Execution Flow

```mermaid
sequenceDiagram
    actor Customer
    participant App as CLI Runtime (app.py)
    participant Graph as LangGraph StateGraph
    participant Sales as Sales Node
    actor Agent as Human Travel Agent
    participant Ops as Operations Node (CSV)
    participant Dec as Decline Node

    Customer->>App: "Need 2 tickets to Hyd on 25th Dec for Ravi"
    App->>Graph: graph.invoke({"message": ...}, thread_id)
    Graph->>Sales: sales(state) -> extract Booking & calculate total
    Sales-->>Graph: state["booking"] = {name: Ravi, hyd, 2, Rs 70000}
    Graph->>Graph: agent_approval(state) -> interrupt()
    Graph-->>App: __interrupt__ (Execution Suspended)
    App->>Agent: "AGENT, approve? Ravi · 2 x hyd · Rs 70000 (yes / no)"
    
    alt Approved (yes)
        Agent->>App: "yes"
        App->>Graph: graph.invoke(Command(resume="yes"), thread_id)
        Graph->>Ops: operations(state) -> save_booking()
        Ops->>Ops: Append record to data/bookings.csv
        Ops-->>App: "Confirmed, Ravi! 2 x hyd for 25th Dec, Rs 70000."
    else Declined (no)
        Agent->>App: "no"
        App->>Graph: graph.invoke(Command(resume="no"), thread_id)
        Graph->>Dec: decline(state)
        Dec-->>App: "Sorry, we can't confirm this booking right now..."
    end

    App-->>Customer: Bot reply displayed
```

---

## 🚀 Setup & Execution

### 1. Install Dependencies
Navigate to the `TravelAgent` directory and install the requirements:
```bash
cd Day-7/TravelAgent
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Set your Groq API key in your environment or inside `Day-7/TravelAgent/.env`:
- **Windows (PowerShell)**:
  ```powershell
  $env:GROQ_API_KEY="your-groq-api-key"
  ```
- **Linux / macOS**:
  ```bash
  export GROQ_API_KEY="your-groq-api-key"
  ```

### 3. Run Unit Tests
```bash
python -m unittest tests/test_travel_agent.py
```

### 4. Run the Interactive Application
```bash
python app.py
```
**Example Session:**
```text
Customer (or 'quit'): Need a tour to hyd for 3 travelers on 25th Dec for Hasini
AGENT, approve? Hasini · 3 x hyd · 25th Dec · visa=False · Rs 105000
yes / no: yes
Bot: Confirmed, Hasini! 3 x hyd for 25th Dec, Rs 105000.
```
