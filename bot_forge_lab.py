"""
Bot Forge Lab — starter Telegram storefront
Python 3.10+ | python-telegram-bot 21.x

This starter:
- Keeps the Bot Forge Lab interface in English.
- Lets a customer choose one of 20 bot templates and a fixed language.
- Charges 250 Telegram Stars (XTR).
- Confirms an order only after Telegram reports successful_payment.

Important:
- This is an order/payment starter, NOT an automatic BotFather bot creator.
- Telegram has no official BotFather API for creating customer bots.
- After payment, fulfillment is manual until you build/deploy each template.
- Orders are kept in memory in this starter; use a database before production.
"""

import os
import uuid
import logging
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup, LabeledPrice
)
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    PreCheckoutQueryHandler, MessageHandler, ContextTypes, filters
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
PRICE_STARS = 250
CURRENCY = "XTR"

BOT_TYPES = [
    "Auto Reply Bot",
    "Online Store Bot",
    "Product Sales Bot",
    "AI Chatbot",
    "Translation Bot",
    "Video Downloader Bot",
    "Image Downloader Bot",
    "Group Management Bot",
    "Group Protection Bot",
    "Welcome Members Bot",
    "Contest Bot",
    "Games Bot",
    "Q&A Bot",
    "News Bot",
    "Weather Bot",
    "Link Shortener Bot",
    "Customer Support Bot",
    "Appointment Booking Bot",
    "Order Management Bot",
    "Education & Training Bot",
]

LANGUAGES = [
    ("English", "en"),
    ("Arabic", "ar"),
    ("French", "fr"),
    ("Spanish", "es"),
    ("German", "de"),
    ("Turkish", "tr"),
    ("Russian", "ru"),
    ("Portuguese", "pt"),
    ("Italian", "it"),
    ("Hindi", "hi"),
    ("Indonesian", "id"),
    ("Urdu", "ur"),
    ("Chinese", "zh"),
    ("Japanese", "ja"),
    ("Other language (specify after payment)", "other"),
]

# Temporary order storage. Replace with a database for production.
PENDING_ORDERS = {}

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
log = logging.getLogger(__name__)


def chunks(items, size=2):
    return [items[i:i + size] for i in range(0, len(items), size)]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton(name, callback_data=f"type:{i}")]
        for i, name in enumerate(BOT_TYPES)
    ]
    await update.message.reply_text(
        "Welcome to Bot Forge Lab!\n\n"
        "Create your own Telegram bot in a few steps.\n"
        "Choose a bot type below. Each bot costs 250 Telegram Stars.",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def choose_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    index = int(query.data.split(":")[1])
    context.user_data["bot_type"] = BOT_TYPES[index]

    keyboard = [
        [InlineKeyboardButton(name, callback_data=f"lang:{code}")]
        for name, code in LANGUAGES
    ]
    await query.edit_message_text(
        f"Selected: {BOT_TYPES[index]}\n\n"
        "Choose the language for your bot.\n"
        "This language will be fixed after creation and cannot be changed "
        "from the bot.",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def choose_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    code = query.data.split(":", 1)[1]
    language = next((name for name, value in LANGUAGES if value == code), None)
    if not language:
        await query.edit_message_text("Invalid language. Please use /start.")
        return

    context.user_data["language"] = language
    order_id = uuid.uuid4().hex
    PENDING_ORDERS[order_id] = {
        "user_id": query.from_user.id,
        "bot_type": context.user_data.get("bot_type"),
        "language": language,
    }

    await query.edit_message_text(
        f"Order summary\n\n"
        f"Bot type: {PENDING_ORDERS[order_id]['bot_type']}\n"
        f"Bot language: {language}\n"
        f"Price: {PRICE_STARS} Telegram Stars\n\n"
        "Press the button below to pay securely with Telegram Stars."
    )

    await context.bot.send_invoice(
        chat_id=query.message.chat_id,
        title="Bot Forge Lab — Bot Setup",
        description=(
            f"{PENDING_ORDERS[order_id]['bot_type']} "
            f"with {language} as its fixed language."
        )[:255],
        payload=f"bfl:{order_id}",
        provider_token="",  # Required empty provider token for Telegram Stars
        currency=CURRENCY,
        prices=[LabeledPrice("Bot setup", PRICE_STARS)],
    )


async def precheckout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.pre_checkout_query
    payload = query.invoice_payload
    order_id = payload.removeprefix("bfl:")
    order = PENDING_ORDERS.get(order_id)

    if not order or order["user_id"] != query.from_user.id:
        await query.answer(
            ok=False,
            error_message="This order could not be found. Please start again.",
        )
        return

    if query.currency != CURRENCY or query.total_amount != PRICE_STARS:
        await query.answer(
            ok=False,
            error_message="The payment details are invalid. Please start again.",
        )
        return

    await query.answer(ok=True)


async def successful_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    payment = update.message.successful_payment
    order_id = payment.invoice_payload.removeprefix("bfl:")
    order = PENDING_ORDERS.pop(order_id, None)

    if not order:
        await update.message.reply_text(
            "Your payment was received, but the order details could not be "
            "loaded. Please contact Bot Forge Lab support and include your "
            "Telegram payment charge ID:\n"
            f"{payment.telegram_payment_charge_id}"
        )
        return

    # In production, save this order and payment charge ID to a database.
    log.info(
        "PAID ORDER %s | user=%s | type=%s | language=%s | charge=%s",
        order_id, order["user_id"], order["bot_type"], order["language"],
        payment.telegram_payment_charge_id,
    )

    await update.message.reply_text(
        "Payment successful! Thank you for choosing Bot Forge Lab.\n\n"
        f"Bot type: {order['bot_type']}\n"
        f"Fixed language: {order['language']}\n"
        f"Paid: {payment.total_amount} Stars\n\n"
        "Your order has been recorded. Bot setup is not automated yet; "
        "the Bot Forge Lab owner must complete the setup and delivery.\n\n"
        f"Order ID: {order_id}"
    )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "Your current selection was cleared. Use /start to begin again."
    )


def main():
    if not BOT_TOKEN:
        raise RuntimeError(
            "Missing BOT_TOKEN. Set it as an environment variable; "
            "do not publish or share your bot token."
        )

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CallbackQueryHandler(choose_type, pattern=r"^type:\d+$"))
    app.add_handler(CallbackQueryHandler(choose_language, pattern=r"^lang:"))
    app.add_handler(PreCheckoutQueryHandler(precheckout))
    app.add_handler(
        MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment)
    )
    app.run_polling()


if __name__ == "__main__":
    main()
