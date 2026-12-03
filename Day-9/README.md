# Day 9: TravelMate End-to-End Multi-Agent AI System (Telegram + HITL + Google Sheets + Gmail)

## 📌 Overview
Day 9 brings together the full **TravelMate** multi-agent architecture into a live, production-style **Telegram Bot** (`python-telegram-bot`) backed by **LangGraph**, **Groq (`openai/gpt-oss-20b`)**, **Google Sheets (`gspread`)**, and **Gmail SMTP**. Customers interact conversationally in Telegram across multi-turn sessions, while booking requests are validated with **Pydantic**, paused via LangGraph's `interrupt()` mechanism for **Owner Approval** (inline Telegram **Approve / Decline** buttons), and persisted to Google Sheets with automated Gmail notifications upon approval.

---

## 📂 Folder & File Structure

```text
Day-9/
├── TravelMate/
│   ├── main.py            # Async Telegram bot, inline Approve/Decline callbacks & HITL resume
│   ├── team.py            # TravelMateState, Supervisor routing & InMemorySaver checkpointer
│   ├── agents.py          # Search, Booking, Support & Owner Approval agents
│   ├── tools.py           # Groq LLM, demo bus inventory, validation, Google Sheets & Gmail SMTP
│   ├── requirements.txt   # Project dependencies
│   ├── .gitignore         # Excludes .env, credentials.json, __pycache__/, *.log, .venv/
│   ├── .env               # Local environment secrets (ignored by Git)
│   └── credentials.json   # Google OAuth / Service Account JSON (ignored by Git)
└── README.md
```

---

## 🎯 Key Concepts & Implementation

### 1. Supervisor Multi-Agent Orchestration ([`TravelMate/team.py`](TravelMate/team.py))
- Uses `TravelMateState` (`TypedDict`) with `Annotated[list, add_messages]` for multi-turn conversation history persisted by `InMemorySaver`.
- **Supervisor (`supervisor`)**:
  - Uses `ChatGroq(model="openai/gpt-oss-20b", temperature=0)` with `.with_structured_output(Decision)` (`search`, `booking`, `support`, `FINISH`).
  - Applies deterministic `done` rules (`approval`, `booking` $\rightarrow$ `owner_approval`, `search`, `support`, `FINISH`) to prevent repeated execution and enforce `recursion_limit: 15`.

### 2. Specialized Agents ([`TravelMate/agents.py`](TravelMate/agents.py))
| Agent / Node | Tools | Responsibilities |
| :--- | :--- | :--- |
| **`search_agent`** | `search_buses` | Extracts origin, destination, and date; asks for missing info; displays demo bus IDs, timings, fares, and available seats. |
| **`booking_agent`** | `search_buses`, `validate_booking_request` | Collects passenger name, bus ID, journey date, and seat count; validates against demo inventory and calculates total fare without confirming. |
| **`support_agent`** | *(None)* | Answers general travel & usage questions without inventing policies or prices. |
| **`owner_approval_node`** | `log_booking`, `send_booking_email` | Pauses execution with LangGraph `interrupt()`; on `Command(resume=...)`, either saves to Google Sheets & notifies via Gmail (`approve`) or rejects politely (`decline`). |

### 3. Tools, Validation & External Persistence ([`TravelMate/tools.py`](TravelMate/tools.py))
- **Demo Bus Catalog (`BUSES`)**: Demonstration routes (`B101` Hyderabad $\rightarrow$ Bangalore, `B102` Hyderabad $\rightarrow$ Bangalore, `B103` Vijayawada $\rightarrow$ Chennai) clearly marked as demo data.
- **Pydantic Validation (`BookingRequest`)**: Enforces required fields, valid bus ID, schedule date match, and `1 <= seats <= available_seats`.
- **Google Sheets (`save_booking_to_sheet`)**: Auto-detects Service Account or OAuth 2.0 Desktop JSON in `credentials.json` via `gspread` and appends confirmed rows (`name`, `bus_id`, `from_city`, `to_city`, `date`, `time`, `seats`, `total`).
- **Gmail Notifications (`send_booking_email`)**: Sends confirmation details over `smtplib.SMTP_SSL("smtp.gmail.com", 465)` using `GMAIL_ADDRESS` and `GMAIL_APP_PASSWORD`.

### 4. Telegram Bot & HITL Flow ([`TravelMate/main.py`](TravelMate/main.py))
- Runs asynchronously with `python-telegram-bot` (`Application`, `CommandHandler`, `MessageHandler`, `CallbackQueryHandler`), executing blocking graph calls via `asyncio.to_thread`.
- Sends validated booking drafts to `OWNER_CHAT_ID` with **Approve** and **Decline** inline buttons (`callback_data` = `approve:<chat_id>` / `decline:<chat_id>`).
- Guards against duplicate clicks by checking `graph.get_state(config)` and removing inline buttons immediately while processing.

---

## 🔄 End-to-End Execution Flow

```mermaid
sequenceDiagram
    actor Customer
    participant Bot as Telegram Bot (main.py)
    participant Graph as LangGraph Supervisor (team.py)
    participant Worker as Search / Booking / Support
    actor Owner as Owner (Telegram)
    participant Ext as Google Sheets & Gmail

    Customer->>Bot: Sends message (search / booking / question)
    Bot->>Graph: graph.invoke(..., thread_id=chat_id)
    Graph->>Worker: Routes via supervisor Decision

    alt Search or Support or Incomplete Booking
        Worker-->>Graph: Reply + done updated
        Graph-->>Bot: FINISH -> Reply sent to Customer
    else Validated Booking Draft
        Worker-->>Graph: booking populated -> owner_approval_node
        Graph-->>Bot: __interrupt__ (Execution Paused)
        Bot-->>Customer: "Booking Request Pending Owner Approval"
        Bot-->>Owner: Booking summary + [Approve] [Decline] buttons

        Owner->>Bot: Taps Approve or Decline
        Bot->>Graph: graph.invoke(Command(resume=action), thread_id)
        alt Approved
            Graph->>Ext: log_booking -> Google Sheets + send_booking_email -> Gmail
            Graph-->>Bot: "Booking Confirmed!"
        else Declined
            Graph-->>Bot: "Booking Declined." (No Sheet write)
        end
        Bot-->>Owner: Decision updated on card
        Bot-->>Customer: Final confirmation / decline reply
    end
```

---

## 🚀 Setup & Execution

### 1. Install Dependencies
```bash
cd Day-9/TravelMate
pip install -r requirements.txt
```

### 2. Configure `.env` and `credentials.json`
Create `Day-9/TravelMate/.env` with:
```env
GROQ_API_KEY=your-groq-api-key
TELEGRAM_BOT_TOKEN=your-telegram-bot-token
SHEET_ID=your-google-sheet-id
GMAIL_ADDRESS=your-gmail-address
GMAIL_APP_PASSWORD=your-gmail-app-password
OWNER_EMAIL=owner-notification-email
OWNER_CHAT_ID=owner-telegram-chat-id
```
Place your Google Service Account or OAuth 2.0 Desktop Client JSON at `Day-9/TravelMate/credentials.json` *(both `.env` and `credentials.json` are excluded by `.gitignore`)*.

### 3. Run the Telegram Bot
```bash
python main.py
```
