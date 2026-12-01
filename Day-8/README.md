# Day 8: Supervisor-Routed Multi-Agent Team (`TravelMate`)

## 📌 Overview
Day 8 implements a **Supervisor-Routed Multi-Agent System** using **LangGraph** and **LangChain**. Instead of a single linear chain or simple one-shot router, **TravelMate** coordinates a team of three specialized agents—**Search Agent**, **Booking Agent**, and **Customer Support Agent**—under a central **Supervisor** node that inspects shared state, enforces deterministic loop-prevention rules, delegates tasks via structured Pydantic decisions, and logs execution traces to `team.log`.

---

## 📂 Folder & File Structure

```text
Day-8/
├── TravelMate/
│   ├── main.py            # Interactive CLI loop, logging setup & recursion guardrails
│   ├── team.py            # Shared state contract, Supervisor node & LangGraph workflow
│   ├── agents.py          # Search, Booking & Support sub-agents and graph node wrappers
│   ├── tools.py           # Groq LLM config, demo bus catalog, search_buses & log_booking
│   ├── requirements.txt   # Python dependencies
│   └── .gitignore         # Ignores .env, team.log, data/, .venv/, __pycache__/
└── README.md
```

---

## 🎯 Key Concepts & Implementation

### 1. Shared State Contract (`TravelMateState`)
Defined in [`TravelMate/team.py`](TravelMate/team.py), all nodes communicate through a typed shared dictionary:
```python
class TravelMateState(TypedDict, total=False):
    message: str       # Customer writes; supervisor and agents read
    reply: str         # Agents write; customer reads
    done: list         # Agents write; supervisor reads
    next: str          # Supervisor writes; router reads
```

### 2. Supervisor Node & Structured Routing (`Decision`)
- Powered by `ChatGroq(model="openai/gpt-oss-20b", temperature=0)` with `.with_structured_output(Decision)` constraining choices to `Literal["search", "booking", "support", "FINISH"]` plus a brief `reason`.
- **Code-Level Loop Prevention**: Before invoking the LLM decider, `supervisor()` checks `state.get("done", [])`. Once `"search"`, `"booking"`, or `"support"` has completed, the supervisor deterministically routes to `"FINISH"` (`END`).
- Every agent node routes back to `"supervisor"` after execution, enabling clean hub-and-spoke orchestration.

### 3. Specialized Sub-Agents ([`TravelMate/agents.py`](TravelMate/agents.py))
| Agent | Tools | Responsibilities |
| :--- | :--- | :--- |
| **`search_agent`** | `search_buses` | Searches routes (`Hyderabad` $\rightarrow$ `Bangalore`, `Vijayawada` $\rightarrow$ `Chennai`), timings, fares, and available seats without inventing data. |
| **`booking_agent`** | `search_buses`, `log_booking` | Collects passenger name, Bus ID, travel date, and seat count; verifies availability, calculates total fare, and requires explicit customer confirmation before calling `log_booking`. |
| **`support_agent`** | *(None)* | Answers general TravelMate questions and explains search/booking workflows without inventing company policies, refunds, or guarantees. |

### 4. Tools, Demo Inventory & CSV Persistence ([`TravelMate/tools.py`](TravelMate/tools.py))
- **Demo Bus Catalog (`BUSES`)**:
  - `B101`: Hyderabad $\rightarrow$ Bangalore | `2026-12-05` | 9:00 PM | Rs. 900 | 12 seats
  - `B102`: Hyderabad $\rightarrow$ Bangalore | `2026-12-05` | 10:00 PM | Rs. 750 | 5 seats
  - `B103`: Vijayawada $\rightarrow$ Chennai | `2026-12-05` | 8:00 PM | Rs. 650 | 8 seats
- **`search_buses(from_city, to_city, date)`**: Case-insensitive city lookup filtered by exact travel date.
- **`log_booking(name, bus_id, date, seats, confirmation)`**:
  - Enforces explicit confirmation (`"confirm"` or `"yes"` in `confirmation`).
  - Validates Bus ID, date match, minimum 1 seat, and available seat capacity.
  - Appends confirmed records (`name`, `bus_id`, `date`, `seats`, `total`) to `data/bookings.csv`.

### 5. CLI Runtime, Logging & Recursion Protection ([`TravelMate/main.py`](TravelMate/main.py))
- Configures `logging` to write both to `team.log` and stdout (`StreamHandler`).
- Invokes the compiled LangGraph workflow with unique `thread_id` values and `recursion_limit: 15`, catching `GraphRecursionError` and unexpected exceptions gracefully.

---

## 🔄 Supervisor Multi-Agent Flow

```mermaid
flowchart TD
    START([START]) --> Sup[Supervisor Node]

    Sup -->|next == 'search'| Search[Search Node<br>search_agent + search_buses]
    Sup -->|next == 'booking'| Book[Booking Node<br>booking_agent + search_buses & log_booking]
    Sup -->|next == 'support'| Support[Support Node<br>support_agent]
    Sup -->|next == 'FINISH'| END([END])

    Search -->|updates reply & done| Sup
    Book -->|updates reply & done| Sup
    Support -->|updates reply & done| Sup
```

---

## 🚀 Setup & Execution

### 1. Install Dependencies
```bash
cd Day-8/TravelMate
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Add your Groq API key to `Day-8/TravelMate/.env` or export it in your shell:
- **`.env` file**:
  ```env
  GROQ_API_KEY=your-groq-api-key
  ```
- **Windows (PowerShell)**:
  ```powershell
  $env:GROQ_API_KEY="your-groq-api-key"
  ```
- **Linux / macOS**:
  ```bash
  export GROQ_API_KEY="your-groq-api-key"
  ```

### 3. Run the Application
```bash
python main.py
```
