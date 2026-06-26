from telegram import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

from db.models import Song


def phone_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [[KeyboardButton("📱 Share phone number", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def remove_keyboard() -> ReplyKeyboardMarkup:
    from telegram import ReplyKeyboardRemove

    return ReplyKeyboardRemove()


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🎮 Daily (5 songs)", callback_data="game:daily")],
            [InlineKeyboardButton("♾️ Classic (endless)", callback_data="game:classic")],
            [InlineKeyboardButton("📊 My level", callback_data="profile:level")],
        ]
    )


def game_actions(session_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("⏭ Skip song", callback_data=f"skip:{session_id}")],
            [InlineKeyboardButton("🔊 More time (+2s/+3s)", callback_data=f"hint:{session_id}")],
        ]
    )


def song_choices(session_id: int, songs: list[Song]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(f"{s.artist} — {s.title}", callback_data=f"pick:{session_id}:{s.id}")]
        for s in songs
    ]
    rows.append([InlineKeyboardButton("❌ None of these", callback_data=f"pick:{session_id}:0")])
    return InlineKeyboardMarkup(rows)


def after_song_menu(mode: str) -> InlineKeyboardMarkup:
    if mode == "daily":
        return InlineKeyboardMarkup(
            [[InlineKeyboardButton("▶️ Next daily song", callback_data="game:daily")]]
        )
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("▶️ Next song", callback_data="game:classic")]]
    )
