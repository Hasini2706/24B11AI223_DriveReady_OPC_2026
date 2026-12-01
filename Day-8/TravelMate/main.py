
import logging
import uuid

from langgraph.errors import GraphRecursionError
from team import graph


# Configure logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(message)s",
    handlers=[
        logging.FileHandler("team.log"),
        logging.StreamHandler()
    ],
    force=True
)


print("=" * 50)
print("       WELCOME TO TRAVELMATE")
print("       Multi-Agent Bus Booking System")
print("=" * 50)

print("\nType a customer message.")
print("Type 'quit' to stop.\n")


while True:

    message = input("Customer: ").strip()

    if message.lower() == "quit":
        print("Thank you for using TravelMate!")
        break

    if not message:
        continue

    config = {
        "configurable": {
            "thread_id": str(uuid.uuid4())
        },
        "recursion_limit": 15
    }

    try:

        result = graph.invoke(
            {
                "message": message,
                "done": []
            },
            config=config
        )

        print("\nTravelMate:", result.get("reply", "No response"))

    except GraphRecursionError:

        print(
            "\nTravelMate: The request took longer than expected. "
            "Please try again."
        )

    except Exception as error:

        logging.getLogger("team").exception("Application error")

        print("\nTravelMate: Something went wrong.")

    print("-" * 50)
