import logging

from sqlalchemy import select
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

from bot.keyboards import main_menu, phone_keyboard, remove_keyboard
from db.models import SessionLocal, User
from utils.log import step, warn

logger = logging.getLogger(__name__)

ASK_PHONE, ASK_USERNAME = range(2)


def get_or_create_user(db, telegram_id: int) -> User:
    user = db.scalar(select(User).where(User.telegram_id == telegram_id))
    if not user:
        user = User(telegram_id=telegram_id)
        db.add(user)
        db.commit()
        db.refresh(user)
        step("register", "New user created", telegram_id=telegram_id)
    return user


def _user_tag(update: Update) -> str:
    user = update.effective_user
    return f"tg_id={user.id} @{user.username or '-'}"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int | None:
    step("register", "/start command", user=_user_tag(update))

    db = SessionLocal()
    try:
        tg_user = update.effective_user
        user = get_or_create_user(db, tg_user.id)

        if user.registered:
            step("register", "Returning user", user=_user_tag(update), username=user.username)
            await update.message.reply_text(
                f"Welcome back, {user.username}! 🎵\n\nChoose a game mode:",
                reply_markup=main_menu(),
            )
            return ConversationHandler.END

        step("register", "New user — asking for phone", user=_user_tag(update))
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
        step("register", "Phone saved", user=_user_tag(update), phone=user.phone)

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
            warn("register", "Invalid username length", user=_user_tag(update), username=username)
            await update.message.reply_text("Username must be 2–32 characters. Try again:")
            return ASK_USERNAME

        user.username = username
        user.registered = True
        db.commit()

        step("register", "Registration complete", user=_user_tag(update), username=username, level=user.level)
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
    step("register", "Registration cancelled", user=_user_tag(update))
    await update.message.reply_text("Cancelled.", reply_markup=remove_keyboard())
    return ConversationHandler.END
