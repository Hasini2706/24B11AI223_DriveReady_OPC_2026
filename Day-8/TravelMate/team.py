
import json
import logging

from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel, Field

from langgraph.graph import StateGraph, START, END

from tools import llm
from agents import search_node, booking_node, support_node


log = logging.getLogger("team")


# 1. SHARED STATE CONTRACT

class TravelMateState(TypedDict, total=False):
    message: str       # Customer writes; supervisor and agents read
    reply: str         # Agents write; customer reads
    done: list         # Agents write; supervisor reads
    next: str          # Supervisor writes; router reads


# 2. SUPERVISOR DECISION

class Decision(BaseModel):
    next: Literal["search", "booking", "support", "FINISH"] = Field(
        description="The next agent to execute"
    )

    reason: str = Field(
        description="One short reason for the decision"
    )


decider = llm.with_structured_output(Decision)


SUPERVISOR_PROMPT = """
You are the supervisor of TravelMate.

Choose the correct agent based on the customer message.

Rules:
- search: Customer wants to find buses, timings, routes or fares.
- booking: Customer wants to reserve bus seats or book tickets.
- support: Customer asks general questions or needs assistance.
- FINISH: The request has already been handled.

Do not select an agent that has already completed its task.
Choose only one next action.
"""


# 3. SUPERVISOR NODE

def supervisor(state: TravelMateState) -> dict:

    done = state.get("done", [])

    # CODE RULES: Prevent agents from running repeatedly

    if "search" in done:
        nxt, reason = "FINISH", "Search completed"

    elif "booking" in done:
        nxt, reason = "FINISH", "Booking handled"

    elif "support" in done:
        nxt, reason = "FINISH", "Support completed"

    else:
        summary = {
            "message": state["message"],
            "done": done
        }

        decision = decider.invoke([
            ("system", SUPERVISOR_PROMPT),
            ("human", json.dumps(summary))
        ])

        nxt = decision.next
        reason = decision.reason

    log.info("Supervisor -> %s (%s)", nxt, reason)

    return {"next": nxt}


# 4. ROUTING FUNCTION

def route(state: TravelMateState) -> str:
    return state["next"]


# 5. BUILD LANGGRAPH WORKFLOW

builder = StateGraph(TravelMateState)

builder.add_node("supervisor", supervisor)
builder.add_node("search", search_node)
builder.add_node("booking", booking_node)
builder.add_node("support", support_node)

builder.add_edge(START, "supervisor")

builder.add_conditional_edges(
    "supervisor",
    route,
    {
        "search": "search",
        "booking": "booking",
        "support": "support",
        "FINISH": END
    }
)

# Every agent reports back to the supervisor

builder.add_edge("search", "supervisor")
builder.add_edge("booking", "supervisor")
builder.add_edge("support", "supervisor")


# 6. COMPILE GRAPH

graph = builder.compile()

print("TravelMate multi-agent team compiled successfully!")
