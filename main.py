import logging
import sys

from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ConversationHandler, MessageHandler, filters

from bot.handlers.game import (
    guess_handler,
    hint_handler,
    pick_handler,
    profile_handler,
    skip_handler,
    start_game_handler,
)
from bot.handlers.registration import (
    ASK_PHONE,
    ASK_USERNAME,
    cancel,
    receive_phone,
    receive_username,
    start,
)
from config import AUDIO_DIR, BOT_TOKEN, CACHE_DIR
from db.models import SessionLocal, init_db
from services.songs import sync_songs_from_json
from utils.log import step

logging.basicConfig(
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    level=logging.INFO,
    stream=sys.stdout,
)
# Quiet noisy libraries — keep our [CATEGORY] logs readable
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("telegram").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)


def build_app() -> Application:
    step("boot", "Starting SongTop bot")

    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN is missing. Add it to your .env file.")

    step("boot", "BOT_TOKEN found")

    init_db()
    step("boot", "Database ready")

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    step("boot", "Cache directories ready", cache=str(CACHE_DIR), audio=str(AUDIO_DIR))

    db = SessionLocal()
    try:
        added = sync_songs_from_json(db)
        step("boot", "Song catalog loaded", new_songs=added)
    finally:
        db.close()

    app = Application.builder().token(BOT_TOKEN).build()

    registration = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            ASK_PHONE: [
                MessageHandler(filters.CONTACT | filters.TEXT & ~filters.COMMAND, receive_phone),
            ],
            ASK_USERNAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_username),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(registration)
    app.add_handler(CallbackQueryHandler(start_game_handler, pattern=r"^game:"))
    app.add_handler(CallbackQueryHandler(hint_handler, pattern=r"^hint:"))
    app.add_handler(CallbackQueryHandler(skip_handler, pattern=r"^skip:"))
    app.add_handler(CallbackQueryHandler(pick_handler, pattern=r"^pick:"))
    app.add_handler(CallbackQueryHandler(profile_handler, pattern=r"^profile:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, guess_handler))

    step("boot", "Handlers registered — bot is ready")
    return app


def main() -> None:
    app = build_app()
    step("boot", "Polling Telegram for updates...")
    app.run_polling(allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    main()
