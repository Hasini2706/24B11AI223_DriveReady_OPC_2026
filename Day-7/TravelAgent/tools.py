import csv, os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()                                   # reads GROQ_API_KEY from .env
llm = ChatGroq(model="qwen/qwen3.8-27b", temperature=0.2, max_retries=3)

PACKAGES = {"banglore": 50000, "chennai": 65000, "hyd": 35000}

def save_booking(booking: dict, path: str = "data/bookings.csv") -> None:
    """Append one approved booking to the bookings file."""
    os.makedirs("data", exist_ok=True)
    is_new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "destination", "travelers", "date", "visa", "total"])
        if is_new:
            writer.writeheader()
        writer.writerow(booking)
