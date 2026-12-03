import asyncio
import logging

from langchain_core.messages import HumanMessage
from langgraph.errors import GraphRecursionError
from langgraph.types import Command
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from team import graph
from tools import OWNER_CHAT_ID, TELEGRAM_BOT_TOKEN

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
# Prevent httpx from logging full bot token URLs
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("travelmate")


def _format_owner_prompt(booking: dict, customer_chat_id: str) -> str:
    return (
        "New TravelMate Booking Approval Request\n\n"
        f"Customer Chat ID: {customer_chat_id}\n"
        f"Passenger: {booking['name']}\n"
        f"Bus ID: {booking['bus_id']}\n"
        f"Route: {booking['from_city']} -> {booking['to_city']}\n"
        f"Date: {booking['date']}\n"
        f"Time: {booking['time']}\n"
        f"Seats: {booking['seats']}\n"
        f"Fare per Seat: Rs. {booking['fare']}\n"
        f"Total Fare: Rs. {booking['total']}"
    )


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    await update.message.reply_text(
        "Welcome to TravelMate! I can help you search demo buses, check fares and availability, "
        "and submit seat booking requests for owner approval.\n\n"
        "Try asking:\n"
        "- Find buses from Hyderabad to Bangalore on 2026-12-05\n"
        "- Book 2 seats on bus B101 for Ravi on 2026-12-05"
    )


async def handle_customer_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return

    chat_id = str(update.effective_chat.id)
    user_text = update.message.text.strip()
    if not user_text:
        return

    config = {
        "configurable": {"thread_id": chat_id},
        "recursion_limit": 15,
    }

    snapshot = await asyncio.to_thread(graph.get_state, config)
    if snapshot and snapshot.next:
        await update.message.reply_text(
            "Your previous booking request is currently awaiting owner approval. "
            "Please wait for the owner's response before submitting another request."
        )
        return

    try:
        result = await asyncio.to_thread(
            graph.invoke,
            {
                "message": user_text,
                "messages": [HumanMessage(content=user_text)],
                "done": [],
                "booking": None,
                "approved": None,
                "customer_chat_id": chat_id,
            },
            config,
        )

        if "__interrupt__" in result:
            payload = result["__interrupt__"][0].value
            booking = payload["booking"]
            if not OWNER_CHAT_ID:
                await update.message.reply_text(
                    "Booking request validated, but owner notification is not configured."
                )
                return

            keyboard = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("Approve", callback_data=f"approve:{chat_id}"),
                    InlineKeyboardButton("Decline", callback_data=f"decline:{chat_id}"),
                ]
            ])
            await update.message.reply_text(
                f"Booking Request Pending Owner Approval\n\n"
                f"Passenger: {booking['name']}\n"
                f"Bus ID: {booking['bus_id']} ({booking['from_city']} -> {booking['to_city']})\n"
                f"Date & Time: {booking['date']} at {booking['time']}\n"
                f"Seats: {booking['seats']}\n"
                f"Total Fare: Rs. {booking['total']}\n\n"
                "Your request has been sent to the owner for approval. Please wait for the owner's decision."
            )
            await context.bot.send_message(
                chat_id=int(OWNER_CHAT_ID),
                text=_format_owner_prompt(booking, chat_id),
                reply_markup=keyboard,
            )
        else:
            await update.message.reply_text(result.get("reply", "How can I help with your travel?"))

    except GraphRecursionError:
        log.warning("GraphRecursionError for chat_id=%s", chat_id)
        await update.message.reply_text(
            "Sorry, that request took too many steps. Please rephrase your search or booking details."
        )
    except Exception as exc:
        log.error("Error processing message for chat_id=%s: %s", chat_id, type(exc).__name__)
        await update.message.reply_text("Sorry, something went wrong while processing your request.")


async def handle_owner_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data:
        return

    await query.answer()

    if OWNER_CHAT_ID and str(update.effective_user.id) != str(OWNER_CHAT_ID):
        await query.edit_message_text("Unauthorized action.")
        return

    if ":" not in query.data:
        return

    action, customer_chat_id = query.data.split(":", 1)
    if action not in ("approve", "decline"):
        return

    config = {
        "configurable": {"thread_id": customer_chat_id},
        "recursion_limit": 15,
    }

    snapshot = await asyncio.to_thread(graph.get_state, config)
    if not snapshot or not snapshot.next:
        await query.edit_message_reply_markup(reply_markup=None)
        return

    original_text = query.message.text if query.message else "Booking request"
    status_label = "APPROVED" if action == "approve" else "DECLINED"
    await query.edit_message_text(f"{original_text}\n\nProcessing ({status_label})...")

    try:
        result = await asyncio.to_thread(graph.invoke, Command(resume=action), config)
        await query.edit_message_text(f"{original_text}\n\nDecision: {status_label}")

        reply = result.get("reply", f"Your booking request was {status_label.lower()}.")
        await context.bot.send_message(chat_id=int(customer_chat_id), text=reply)
    except Exception as exc:
        log.error("Error resuming approval for thread=%s: %s", customer_chat_id, type(exc).__name__)
        await query.edit_message_text(f"{original_text}\n\nFailed to process approval decision.")


def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN is missing from environment / .env.")

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CallbackQueryHandler(handle_owner_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_customer_message))

    log.info("TravelMate Telegram Bot is running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
