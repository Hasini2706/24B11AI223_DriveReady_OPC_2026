import json
import logging
from typing import Annotated, Literal

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from agents import booking_node, owner_approval_node, search_node, support_node
from tools import llm

log = logging.getLogger("travelmate")


class TravelMateState(TypedDict, total=False):
    message: str
    messages: Annotated[list, add_messages]
    reply: str
    done: list
    next: str
    booking: dict | None
    approved: bool | None
    customer_chat_id: str


class Decision(BaseModel):
    next: Literal["search", "booking", "support", "FINISH"] = Field(
        description="The next agent to execute"
    )
    reason: str = Field(description="Brief reason for the routing decision")


decider = llm.with_structured_output(Decision)

SUPERVISOR_PROMPT = """
You are the Supervisor Agent of TravelMate, a bus travel assistant.

Choose the single best agent for the customer's latest message:
- search: Customer wants to find buses, routes, timings, distances, fares, or seat availability.
- booking: Customer wants to book or reserve bus seats, or is providing requested booking details (name, bus ID, date, or seats).
- support: Customer asks general questions, greetings, or needs help with how TravelMate works.
- FINISH: The request has already been handled.

Do not select an agent that has already run in `done`.
Choose only one next action.
"""


def _recent_context(messages: list) -> list[dict]:
    context = []
    for msg in messages[-4:]:
        if isinstance(msg, HumanMessage):
            context.append({"role": "user", "content": str(msg.content)})
        elif isinstance(msg, AIMessage) and msg.content:
            context.append({"role": "assistant", "content": str(msg.content)})
    return context


def supervisor(state: TravelMateState) -> dict:
    done = state.get("done", [])

    if "approval" in done:
        nxt, reason = "FINISH", "Owner approval workflow completed"
    elif "booking" in done and state.get("booking"):
        nxt, reason = "owner_approval", "Validated booking requires owner approval"
    elif "search" in done:
        nxt, reason = "FINISH", "Search completed"
    elif "booking" in done:
        nxt, reason = "FINISH", "Booking response sent"
    elif "support" in done:
        nxt, reason = "FINISH", "Support completed"
    else:
        summary = {
            "latest_message": state["message"],
            "recent_conversation": _recent_context(state.get("messages", [])),
            "done": done,
        }
        decision = decider.invoke([
            ("system", SUPERVISOR_PROMPT),
            ("human", json.dumps(summary)),
        ])
        nxt = decision.next
        reason = decision.reason

    log.info("Supervisor -> %s (%s)", nxt, reason)
    return {"next": nxt}


def route(state: TravelMateState) -> str:
    return state["next"]


builder = StateGraph(TravelMateState)

builder.add_node("supervisor", supervisor)
builder.add_node("search", search_node)
builder.add_node("booking", booking_node)
builder.add_node("support", support_node)
builder.add_node("owner_approval", owner_approval_node)

builder.add_edge(START, "supervisor")

builder.add_conditional_edges(
    "supervisor",
    route,
    {
        "search": "search",
        "booking": "booking",
        "support": "support",
        "owner_approval": "owner_approval",
        "FINISH": END,
    },
)

builder.add_edge("search", "supervisor")
builder.add_edge("booking", "supervisor")
builder.add_edge("support", "supervisor")
builder.add_edge("owner_approval", "supervisor")

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)
