
import os
import csv
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.tools import tool

# Load Groq API key from .env
load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY not found. Add it to your .env file.")

# Initialize LLM
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0
)

# Demo bus database
BUSES = [
    {
        "bus_id": "B101",
        "from_city": "Hyderabad",
        "to_city": "Bangalore",
        "date": "2026-12-05",
        "time": "9:00 PM",
        "fare": 900,
        "seats": 12
    },
    {
        "bus_id": "B102",
        "from_city": "Hyderabad",
        "to_city": "Bangalore",
        "date": "2026-12-05",
        "time": "10:00 PM",
        "fare": 750,
        "seats": 5
    },
    {
        "bus_id": "B103",
        "from_city": "Vijayawada",
        "to_city": "Chennai",
        "date": "2026-12-05",
        "time": "8:00 PM",
        "fare": 650,
        "seats": 8
    }
]


@tool
def search_buses(from_city: str, to_city: str, date: str) -> str:
    """Search demo buses using source city, destination city and travel date."""

    results = [
        bus for bus in BUSES
        if bus["from_city"].lower() == from_city.lower()
        and bus["to_city"].lower() == to_city.lower()
        and bus["date"] == date
    ]

    if not results:
        return "No matching demo buses found."

    return str(results)


@tool
def log_booking(
    name: str,
    bus_id: str,
    date: str,
    seats: int,
    confirmation: str
) -> str:
    """Save a booking only when the customer explicitly confirms it."""

    if "confirm" not in confirmation.lower() and "yes" not in confirmation.lower():
        return "Booking not saved. Explicit customer confirmation is required."

    bus = next(
        (b for b in BUSES if b["bus_id"].lower() == bus_id.lower()),
        None
    )

    if not bus:
        return "Invalid Bus ID."

    if bus["date"] != date:
        return "The selected date does not match this bus."

    if seats < 1:
        return "Number of seats must be at least 1."

    if seats > bus["seats"]:
        return f"Only {bus['seats']} seats are available."

    total = bus["fare"] * seats

    os.makedirs("data", exist_ok=True)
    file_path = "data/bookings.csv"
    file_exists = os.path.exists(file_path)

    with open(file_path, "a", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["name", "bus_id", "date", "seats", "total"]
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow({
            "name": name,
            "bus_id": bus_id,
            "date": date,
            "seats": seats,
            "total": total
        })

    return (
        f"Booking successful! Passenger: {name}, "
        f"Bus: {bus_id}, Seats: {seats}, "
        f"Date: {date}, Total: Rs. {total}"
    )


print("TravelMate tools initialized successfully!")
