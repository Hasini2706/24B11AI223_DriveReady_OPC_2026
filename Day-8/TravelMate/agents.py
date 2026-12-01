
import logging

from langchain.agents import create_agent
from tools import llm, search_buses, log_booking

log = logging.getLogger("team")


# AGENT 1: SEARCH AGENT

SEARCH_PROMPT = """
You are the Search Agent for TravelMate.

Your responsibilities:
- Find buses between cities.
- Check travel dates.
- Show bus IDs, timings, fares and available seats.
- Use search_buses for bus searches.
- Never invent bus details or availability.
- If information is missing, ask the customer.
- Keep answers simple and clear.
"""

search_agent = create_agent(
    model=llm,
    tools=[search_buses],
    system_prompt=SEARCH_PROMPT
)


# AGENT 2: BOOKING AGENT

BOOKING_PROMPT = """
You are the Booking Agent for TravelMate.

Your responsibilities:
- Help customers book bus tickets.
- Collect passenger name, Bus ID, travel date and number of seats.
- Use search_buses to verify the selected bus.
- Calculate the total fare using the returned bus fare.
- Ask the customer to explicitly confirm the booking.
- Call log_booking only when the customer has explicitly confirmed.
- Pass the customer's actual confirmation message to the confirmation argument.
- Never claim a booking is successful unless log_booking confirms it.
- Never book more seats than are available.
"""

booking_agent = create_agent(
    model=llm,
    tools=[search_buses, log_booking],
    system_prompt=BOOKING_PROMPT
)


# AGENT 3: SUPPORT AGENT

SUPPORT_PROMPT = """
You are the Customer Support Agent for TravelMate.

Your responsibilities:
- Answer general questions about TravelMate.
- Explain how to search for buses and book tickets.
- Help customers understand the booking process.
- If a customer asks about cancellation, refunds or policies
  that are not provided, say that the information is not available.
- Never invent company policies, prices or guarantees.
- Keep answers friendly and concise.
"""

support_agent = create_agent(
    model=llm,
    tools=[],
    system_prompt=SUPPORT_PROMPT
)


# AGENT NODE FUNCTIONS

def run_agent(agent, message):
    result = agent.invoke({
        "messages": [
            {"role": "user", "content": message}
        ]
    })

    return result["messages"][-1].content


def search_node(state: dict) -> dict:
    reply = run_agent(search_agent, state["message"])

    log.info("Search Agent completed")

    return {
        "reply": reply,
        "done": state.get("done", []) + ["search"]
    }


def booking_node(state: dict) -> dict:
    reply = run_agent(booking_agent, state["message"])

    log.info("Booking Agent completed")

    return {
        "reply": reply,
        "done": state.get("done", []) + ["booking"]
    }


def support_node(state: dict) -> dict:
    reply = run_agent(support_agent, state["message"])

    log.info("Support Agent completed")

    return {
        "reply": reply,
        "done": state.get("done", []) + ["support"]
    }


print("All three TravelMate agents created successfully!")
