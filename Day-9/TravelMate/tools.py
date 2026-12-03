import json
import logging
import os
import smtplib
from email.message import EmailMessage
from typing import Optional

import gspread
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from langchain.tools import tool
from langchain_groq import ChatGroq
from pydantic import BaseModel, Field

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)

log = logging.getLogger("travelmate")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
SHEET_ID = os.getenv("SHEET_ID", "").strip()
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS", "").strip()
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "").strip()
OWNER_EMAIL = os.getenv("OWNER_EMAIL", "").strip()
OWNER_CHAT_ID = os.getenv("OWNER_CHAT_ID", "").strip()
CREDENTIALS_FILE = os.path.join(BASE_DIR, "credentials.json")

MODEL_NAME = "openai/gpt-oss-20b"

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing from environment / .env.")

llm = ChatGroq(
    model=MODEL_NAME,
    temperature=0,
    api_key=GROQ_API_KEY,
)

# Demo bus inventory (for demonstration only, not live real-world inventory)
BUSES = {
    "B101": {
        "from_city": "Hyderabad",
        "to_city": "Bangalore",
        "date": "2026-12-05",
        "time": "9:00 PM",
        "distance": 570,
        "fare": 900,
        "seats": 12,
    },
    "B102": {
        "from_city": "Hyderabad",
        "to_city": "Bangalore",
        "date": "2026-12-05",
        "time": "10:00 PM",
        "distance": 570,
        "fare": 750,
        "seats": 5,
    },
    "B103": {
        "from_city": "Vijayawada",
        "to_city": "Chennai",
        "date": "2026-12-05",
        "time": "8:00 PM",
        "distance": 450,
        "fare": 650,
        "seats": 8,
    },
}

SHEET_HEADERS = ["name", "bus_id", "from_city", "to_city", "date", "time", "seats", "total"]
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


class BookingRequest(BaseModel):
    """Validated bus booking details."""
    name: str = Field(min_length=1, description="Passenger full name")
    bus_id: str = Field(min_length=1, description="Selected demo bus ID (e.g. B101)")
    date: str = Field(min_length=8, description="Journey date in YYYY-MM-DD format")
    seats: int = Field(ge=1, description="Number of seats requested")


def _find_bus(bus_id: str) -> Optional[tuple[str, dict]]:
    key = bus_id.strip().upper()
    if key in BUSES:
        return key, BUSES[key]
    return None


def validate_booking_details(name: str, bus_id: str, date: str, seats: int) -> tuple[bool, dict | str]:
    """Validate booking fields against the demo bus schedule without confirming."""
    try:
        req = BookingRequest(name=name.strip(), bus_id=bus_id.strip().upper(), date=date.strip(), seats=seats)
    except Exception as exc:
        return False, f"Invalid booking details: {exc}"

    match = _find_bus(req.bus_id)
    if not match:
        return False, f"Bus ID '{req.bus_id}' was not found in the demo bus schedule."

    canonical_id, bus = match
    if bus["date"] != req.date:
        return False, f"Demo bus {canonical_id} only operates on {bus['date']}, not {req.date}."
    if req.seats > bus["seats"]:
        return False, f"Only {bus['seats']} seat(s) are currently available on demo bus {canonical_id}."

    total = bus["fare"] * req.seats
    return True, {
        "name": req.name,
        "bus_id": canonical_id,
        "from_city": bus["from_city"],
        "to_city": bus["to_city"],
        "date": req.date,
        "time": bus["time"],
        "seats": req.seats,
        "fare": bus["fare"],
        "total": total,
    }


def _get_gspread_client() -> gspread.Client:
    """Authorize gspread using either a Service Account JSON or OAuth Client JSON."""
    with open(CREDENTIALS_FILE, "r", encoding="utf-8") as f:
        cred_data = json.load(f)

    if cred_data.get("type") == "service_account":
        creds = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=SCOPES)
        return gspread.authorize(creds)

    if "installed" in cred_data or "web" in cred_data:
        return gspread.oauth(scopes=SCOPES, credentials_filename=CREDENTIALS_FILE)

    raise ValueError("Unsupported credentials.json format. Expected service_account or OAuth client JSON.")


def save_booking_to_sheet(booking: dict) -> None:
    """Append an approved booking row to Google Sheets."""
    if not os.path.exists(CREDENTIALS_FILE):
        raise FileNotFoundError("credentials.json not found in the project folder.")
    if not SHEET_ID:
        raise ValueError("SHEET_ID is not configured in .env.")

    client = _get_gspread_client()
    sheet = client.open_by_key(SHEET_ID)
    ws = sheet.sheet1

    if not ws.get_all_values():
        ws.append_row(SHEET_HEADERS)

    ws.append_row([
        booking["name"],
        booking["bus_id"],
        booking["from_city"],
        booking["to_city"],
        booking["date"],
        booking["time"],
        booking["seats"],
        booking["total"],
    ])


def send_booking_email(booking: dict, status: str = "CONFIRMED") -> tuple[bool, str]:
    """Send a booking notification email to the owner via Gmail SMTP."""
    if not all([GMAIL_ADDRESS, GMAIL_APP_PASSWORD, OWNER_EMAIL]):
        return False, "Gmail notification skipped: email settings are incomplete in .env."

    msg = EmailMessage()
    msg["Subject"] = f"TravelMate Booking {status}: {booking['bus_id']} ({booking['name']})"
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = OWNER_EMAIL
    msg.set_content(
        f"TravelMate Demo Bus Booking Notification\n\n"
        f"Status: {status}\n"
        f"Passenger: {booking['name']}\n"
        f"Bus ID: {booking['bus_id']}\n"
        f"Route: {booking['from_city']} -> {booking['to_city']}\n"
        f"Journey Date: {booking['date']}\n"
        f"Departure Time: {booking['time']}\n"
        f"Seats: {booking['seats']}\n"
        f"Fare per Seat: Rs. {booking['fare']}\n"
        f"Total Fare: Rs. {booking['total']}\n"
    )

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as smtp:
            smtp.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            smtp.send_message(msg)
        return True, "Owner notified via Gmail."
    except Exception as exc:
        log.warning("Gmail notification failed: %s", type(exc).__name__)
        return False, f"Gmail notification failed ({type(exc).__name__})."


@tool
def search_buses(from_city: str, to_city: str, date: str) -> str:
    """Search demo buses by origin city, destination city, and journey date (YYYY-MM-DD)."""
    matches = []
    for bus_id, bus in BUSES.items():
        if (
            bus["from_city"].lower() == from_city.strip().lower()
            and bus["to_city"].lower() == to_city.strip().lower()
            and bus["date"] == date.strip()
            and bus["seats"] > 0
        ):
            matches.append(
                f"{bus_id}: {bus['from_city']} to {bus['to_city']} | Date: {bus['date']} | "
                f"Time: {bus['time']} | Distance: {bus['distance']} km | "
                f"Fare: Rs. {bus['fare']} per seat | Available seats: {bus['seats']}"
            )
    if not matches:
        return "No matching demo buses found for that route and date."
    return "Demo bus schedule (for demonstration only):\n" + "\n".join(matches)


@tool
def validate_booking_request(name: str, bus_id: str, date: str, seats: int) -> str:
    """Validate passenger booking details and calculate total fare before owner approval."""
    ok, result = validate_booking_details(name=name, bus_id=bus_id, date=date, seats=seats)
    if not ok:
        return json.dumps({"valid": False, "error": result})
    return json.dumps({"valid": True, "booking": result})


@tool
def log_booking(name: str, bus_id: str, date: str, seats: int) -> str:
    """Save an owner-approved bus booking to Google Sheets and update demo seat availability."""
    ok, result = validate_booking_details(name=name, bus_id=bus_id, date=date, seats=seats)
    if not ok:
        return f"Booking failed: {result}"

    booking = result
    try:
        save_booking_to_sheet(booking)
    except Exception as exc:
        detail = str(exc) or str(getattr(exc, "__cause__", "")) or type(exc).__name__
        log.warning("Google Sheets save failed: %s", type(exc).__name__)
        return f"Booking could not be saved to Google Sheets: {type(exc).__name__} ({detail})"

    BUSES[booking["bus_id"]]["seats"] -= booking["seats"]
    return (
        f"Booking confirmed and saved to Google Sheets! "
        f"Passenger: {booking['name']}, Bus: {booking['bus_id']} "
        f"({booking['from_city']} to {booking['to_city']}), "
        f"Date: {booking['date']} at {booking['time']}, "
        f"Seats: {booking['seats']}, Total Fare: Rs. {booking['total']}."
    )
