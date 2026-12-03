import json
import logging

from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.types import interrupt

from tools import (
    llm,
    log_booking,
    search_buses,
    send_booking_email,
    validate_booking_request,
)

log = logging.getLogger("travelmate")

SEARCH_PROMPT = """
You are the Bus Search Agent for TravelMate.

Your responsibilities:
- Help customers search demo buses between cities on a journey date.
- Identify origin city, destination city, and journey date (YYYY-MM-DD).
- If any search detail is missing, ask the customer politely for it.
- Call search_buses once origin, destination, and date are known.
- Present available buses clearly with bus ID, timing, fare, and available seats.
- Note briefly that schedules and seats are demo data, not live real-world inventory.
- Never invent bus availability, routes, timings, or prices.
- Keep responses clear and concise.
"""

BOOKING_PROMPT = """
You are the Booking Agent for TravelMate.

Your responsibilities:
- Collect all four required booking details:
  1. Passenger name
  2. Bus ID (e.g., B101, B102, B103)
  3. Journey date (YYYY-MM-DD)
  4. Number of seats
- Use search_buses if you need to check or verify bus schedules and fares.
- If any of the four details are missing, ask the customer for the missing details.
- Once all four details are available, call validate_booking_request(name, bus_id, date, seats).
- If validation fails (invalid bus ID, date mismatch, or insufficient seats), explain the issue clearly and ask the customer to adjust their request.
- If validation succeeds, reply in plain text (no markdown **) stating "Booking Request Pending Owner Approval" with the bus details and calculated total fare.
- NEVER use words like "Accepted", "Confirmed", or "Booked" at this stage.
- Keep responses clear and concise.
"""

SUPPORT_PROMPT = """
You are the Customer Support Agent for TravelMate.

Your responsibilities:
- Answer general travel and TravelMate questions concisely and politely.
- Explain how to search demo buses (origin, destination, date) and request a seat booking (name, bus ID, date, seats, followed by owner approval).
- Clarify that TravelMate bus schedules are demo data, not live real-world inventory.
- If asked about cancellations, refunds, live tracking, or policies not defined here, say that information is not available.
- Never invent company policies, prices, routes, or guarantees.
"""

search_agent = create_agent(
    model=llm,
    tools=[search_buses],
    system_prompt=SEARCH_PROMPT,
)

booking_agent = create_agent(
    model=llm,
    tools=[search_buses, validate_booking_request],
    system_prompt=BOOKING_PROMPT,
)

support_agent = create_agent(
    model=llm,
    tools=[],
    system_prompt=SUPPORT_PROMPT,
)


def _to_agent_messages(history: list, current_message: str) -> list[dict]:
    converted = []
    for msg in history[-8:]:
        if isinstance(msg, HumanMessage):
            converted.append({"role": "user", "content": str(msg.content)})
        elif isinstance(msg, AIMessage) and msg.content:
            converted.append({"role": "assistant", "content": str(msg.content)})
        elif isinstance(msg, dict) and msg.get("role") in ("user", "assistant") and msg.get("content"):
            converted.append({"role": msg["role"], "content": str(msg["content"])})
    if not converted or converted[-1].get("content") != current_message:
        converted.append({"role": "user", "content": current_message})
    return converted


def _extract_validated_booking(messages: list, start_idx: int) -> dict | None:
    for msg in reversed(messages[start_idx:]):
        if isinstance(msg, ToolMessage) and getattr(msg, "name", "") == "validate_booking_request":
            try:
                payload = json.loads(str(msg.content))
                if payload.get("valid") and isinstance(payload.get("booking"), dict):
                    return payload["booking"]
            except Exception:
                continue
    return None


def search_node(state: dict) -> dict:
    agent_input = _to_agent_messages(state.get("messages", []), state["message"])
    result = search_agent.invoke({"messages": agent_input})
    reply = str(result["messages"][-1].content)
    log.info("Search Agent completed")
    return {
        "reply": reply,
        "done": state.get("done", []) + ["search"],
        "messages": [AIMessage(content=reply)],
    }


def booking_node(state: dict) -> dict:
    agent_input = _to_agent_messages(state.get("messages", []), state["message"])
    result = booking_agent.invoke({"messages": agent_input})
    reply = str(result["messages"][-1].content)
    validated_booking = _extract_validated_booking(result["messages"], len(agent_input))
    log.info("Booking Agent completed (validated=%s)", bool(validated_booking))
    return {
        "reply": reply,
        "booking": validated_booking,
        "done": state.get("done", []) + ["booking"],
        "messages": [AIMessage(content=reply)],
    }


def support_node(state: dict) -> dict:
    agent_input = _to_agent_messages(state.get("messages", []), state["message"])
    result = support_agent.invoke({"messages": agent_input})
    reply = str(result["messages"][-1].content)
    log.info("Support Agent completed")
    return {
        "reply": reply,
        "done": state.get("done", []) + ["support"],
        "messages": [AIMessage(content=reply)],
    }


def owner_approval_node(state: dict) -> dict:
    booking = state.get("booking") or {}
    decision = interrupt({
        "question": "Approve this bus booking?",
        "booking": booking,
        "customer_chat_id": state.get("customer_chat_id", ""),
    })

    approved = str(decision).strip().lower() in ("approve", "approved", "yes", "y")
    if approved:
        sheet_result = log_booking.invoke({
            "name": booking["name"],
            "bus_id": booking["bus_id"],
            "date": booking["date"],
            "seats": booking["seats"],
        })
        email_ok, email_msg = send_booking_email(booking, status="CONFIRMED")
        log.info("Owner approved booking for %s (%s); email_ok=%s", booking.get("name"), booking.get("bus_id"), email_ok)
        reply = (
            f"Booking Confirmed!\n"
            f"Passenger: {booking['name']}\n"
            f"Bus: {booking['bus_id']} ({booking['from_city']} to {booking['to_city']})\n"
            f"Date & Time: {booking['date']} at {booking['time']}\n"
            f"Seats: {booking['seats']}\n"
            f"Total Fare: Rs. {booking['total']}\n\n"
            f"{sheet_result}\n"
            f"{email_msg}"
        )
    else:
        log.info("Owner declined booking for %s (%s)", booking.get("name"), booking.get("bus_id"))
        reply = (
            f"Booking Declined.\n"
            f"Sorry {booking.get('name', 'Customer')}, your booking request for "
            f"{booking.get('seats', '')} seat(s) on bus {booking.get('bus_id', '')} "
            f"({booking.get('date', '')}) was declined by the owner."
        )

    return {
        "approved": approved,
        "reply": reply,
        "booking": None,
        "done": state.get("done", []) + ["approval"],
        "messages": [AIMessage(content=reply)],
    }
