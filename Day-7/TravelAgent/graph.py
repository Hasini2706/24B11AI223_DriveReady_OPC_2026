from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt
from tools import llm, PACKAGES, save_booking

class Booking(BaseModel):
    """A travel booking taken from a customer's message."""
    name: str = Field(description="Customer's first name")
    destination: Literal["banglore", "chennai", "hyd"] = Field(description="Package destination: banglore, chennai, or hyd")
    travelers: int = Field(description="How many travelers", ge=1)
    date: str = Field(default="TBD", description="Travel date as the customer said it")
    visa: bool = Field(default=False, description="True if the customer asked for visa assistance")

class TravelState(TypedDict, total=False):
    message: str
    booking: dict
    approved: bool
    reply: str

extractor = llm.with_structured_output(Booking)

def sales(state: TravelState) -> dict:                 # Sales & Support: prepare a draft
    booking = extractor.invoke(state["message"])
    dest = booking.destination.lower()
    total = PACKAGES.get(dest, 35000) * booking.travelers
    return {"booking": {**booking.model_dump(), "total": total}}

def agent_approval(state: TravelState) -> dict:        # pause and ask the travel agent
    decision = interrupt({"question": "Approve this booking?", "booking": state["booking"]})
    return {"approved": str(decision).strip().lower() in ("yes", "y")}

def operations(state: TravelState) -> dict:            # Operations: save only after a yes
    b = state["booking"]
    save_booking(b)
    return {"reply": f"Confirmed, {b['name']}! {b['travelers']} x {b['destination']} for {b['date']}, Rs {b['total']}."}

def decline(state: TravelState) -> dict:
    return {"reply": "Sorry, we can't confirm this booking right now. The agent will contact you shortly."}

def after_approval(state: TravelState) -> str:
    return "operations" if state["approved"] else "decline"

builder = StateGraph(TravelState)
builder.add_node("sales", sales)
builder.add_node("agent_approval", agent_approval)
builder.add_node("operations", operations)
builder.add_node("decline", decline)
builder.add_edge(START, "sales")
builder.add_edge("sales", "agent_approval")
builder.add_conditional_edges("agent_approval", after_approval,
                              {"operations": "operations", "decline": "decline"})
builder.add_edge("operations", END)
builder.add_edge("decline", END)
graph = builder.compile(checkpointer=InMemorySaver())
