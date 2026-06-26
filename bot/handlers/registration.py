import logging

from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

from sqlalchemy import select

from bot.keyboards import main_menu, phone_keyboard, remove_keyboard
from db.models import SessionLocal, User

logger = logging.getLogger(__name__)

ASK_PHONE, ASK_USERNAME = range(2)


def get_or_create_user(db, telegram_id: int) -> User:
    user = db.scalar(select(User).where(User.telegram_id == telegram_id))
    if not user:
        user = User(telegram_id=telegram_id)
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int | None:
    db = SessionLocal()
    try:
        tg_user = update.effective_user
        user = get_or_create_user(db, tg_user.id)

        if user.registered:
            await update.message.reply_text(
                f"Welcome back, {user.username}! 🎵\n\nChoose a game mode:",
                reply_markup=main_menu(),
            )
            return ConversationHandler.END

        await update.message.reply_text(
            "Welcome to SongTop! 🎶\n\n"
            "Guess Uzbek songs from short clips.\n\n"
            "First, share your phone number (optional, for our records):",
            reply_markup=phone_keyboard(),
        )
        return ASK_PHONE
    finally:
        db.close()


async def receive_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db = SessionLocal()
    try:
        user = get_or_create_user(db, update.effective_user.id)

        if update.message.contact:
            user.phone = update.message.contact.phone_number
        else:
            user.phone = update.message.text

        db.commit()

        await update.message.reply_text(
            "Great! Now choose a username:",
            reply_markup=remove_keyboard(),
        )
        return ASK_USERNAME
    finally:
        db.close()


async def receive_username(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db = SessionLocal()
    try:
        user = get_or_create_user(db, update.effective_user.id)
        username = update.message.text.strip()

        if len(username) < 2 or len(username) > 32:
            await update.message.reply_text("Username must be 2–32 characters. Try again:")
            return ASK_USERNAME

        user.username = username
        user.registered = True
        db.commit()

        await update.message.reply_text(
            f"You're all set, {username}! 🎉\n\n"
            f"Your level: *{user.level}* (easy → medium → hard → impossible)\n\n"
            "Choose a game mode:",
            parse_mode="Markdown",
            reply_markup=main_menu(),
        )
        return ConversationHandler.END
    finally:
        db.close()


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("Cancelled.", reply_markup=remove_keyboard())
    return ConversationHandler.END
