import logging

from sqlalchemy import select
from telegram import Update
from telegram.ext import ContextTypes

from bot.keyboards import after_song_menu, game_actions, main_menu, song_choices
from config import CLIP_DURATIONS
from db.models import GameMode, GameSession, SessionLocal, Song, User
from services.audio import get_clip
from services.game import daily_progress, extend_clip, get_active_session, start_game
from services.songs import maybe_level_up, record_play, search_songs

logger = logging.getLogger(__name__)


def _get_user(db, telegram_id: int) -> User | None:
    return db.scalar(
        select(User).where(User.telegram_id == telegram_id, User.registered == True)  # noqa: E712
    )


async def _send_clip(update: Update, session: GameSession, song: Song) -> None:
    seconds = CLIP_DURATIONS[session.clip_index]
    clip_path = await get_clip(song.url, session.clip_index)

    chat = update.effective_chat
    with open(clip_path, "rb") as audio:
        await chat.send_audio(
            audio=audio,
            title=f"Guess this song ({seconds}s)",
            performer="SongTop",
            caption=f"🎧 Listen to {seconds} seconds.\nType the *artist* or *song name*.",
            parse_mode="Markdown",
            reply_markup=game_actions(session.id),
        )


async def start_game_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    mode_str = query.data.split(":")[1]
    mode = GameMode(mode_str)

    db = SessionLocal()
    try:
        user = _get_user(db, update.effective_user.id)
        if not user:
            await query.edit_message_text("Please /start and register first.")
            return

        if mode == GameMode.DAILY:
            played, total = daily_progress(db, user)
            if played >= total:
                await query.edit_message_text(
                    f"You finished today's daily challenge ({total}/{total})! 🌙\nCome back tomorrow.",
                    reply_markup=main_menu(),
                )
                return

        session = start_game(db, user, mode)
        if not session:
            await query.edit_message_text(
                f"No songs available for level *{user.level}*.\nAdd more songs to `data/songs.json`.",
                parse_mode="Markdown",
                reply_markup=main_menu(),
            )
            return

        song = db.get(Song, session.song_id)
        if mode == GameMode.DAILY:
            played, total = daily_progress(db, user)
            header = f"📅 Daily {played + 1}/{total} · Level: {user.level}\n\nStarting..."
        else:
            header = f"♾️ Classic · Level: {user.level}\n\nStarting..."

        await query.edit_message_text(header)
        await _send_clip(update, session, song)
    finally:
        db.close()


async def hint_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    session_id = int(query.data.split(":")[1])
    db = SessionLocal()
    try:
        session = db.get(GameSession, session_id)
        if not session or not session.active:
            await query.message.reply_text("Session expired. Start a new game from the menu.")
            return

        if not extend_clip(session):
            await query.answer("Already at maximum clip length (8s)!", show_alert=True)
            return

        db.commit()
        song = db.get(Song, session.song_id)
        seconds = CLIP_DURATIONS[session.clip_index]
        await query.message.reply_text(f"🔊 Here is {seconds} seconds:")
        await _send_clip(update, session, song)
    finally:
        db.close()


async def skip_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    session_id = int(query.data.split(":")[1])
    db = SessionLocal()
    try:
        session = db.get(GameSession, session_id)
        if not session or not session.active:
            await query.message.reply_text("Session expired.")
            return

        song = db.get(Song, session.song_id)
        session.active = False
        session.answered = True
        record_play(db, session.user_id, session.song_id, skipped=True)
        db.commit()

        await query.message.reply_text(
            f"Skipped. The song was *{song.artist} — {song.title}*.",
            parse_mode="Markdown",
            reply_markup=after_song_menu(session.mode),
        )
    finally:
        db.close()


async def guess_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return

    db = SessionLocal()
    try:
        user = _get_user(db, update.effective_user.id)
        if not user:
            await update.message.reply_text("Please /start and register first.")
            return

        session = get_active_session(db, user)
        if not session:
            await update.message.reply_text("No active game. Choose a mode:", reply_markup=main_menu())
            return

        query_text = update.message.text.strip()
        matches = search_songs(db, query_text, level=user.level)

        if not matches:
            await update.message.reply_text(
                "No matches found. Try another name or use the buttons below the clip.",
                reply_markup=game_actions(session.id),
            )
            return

        if len(matches) == 1:
            await _resolve_answer(update, db, session, matches[0].id)
        else:
            await update.message.reply_text(
                f"Found {len(matches)} songs — pick one:",
                reply_markup=song_choices(session.id, matches),
            )
    finally:
        db.close()


async def pick_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    _, session_id, song_id = query.data.split(":")
    session_id = int(session_id)
    song_id = int(song_id)

    db = SessionLocal()
    try:
        session = db.get(GameSession, session_id)
        if not session or not session.active:
            await query.message.reply_text("Session expired.")
            return

        if song_id == 0:
            await query.message.reply_text(
                "Not in the list? Try again or request more time.",
                reply_markup=game_actions(session.id),
            )
            return

        await _resolve_answer(update, db, session, song_id, via_callback=True)
    finally:
        db.close()


async def _resolve_answer(
    update: Update,
    db,
    session: GameSession,
    picked_song_id: int,
    *,
    via_callback: bool = False,
) -> None:
    correct_song = db.get(Song, session.song_id)
    user = db.get(User, session.user_id)
    is_correct = picked_song_id == session.song_id

    session.active = False
    session.answered = True
    record_play(db, session.user_id, session.song_id, correct=is_correct)
    db.commit()

    reply = update.callback_query.message if via_callback else update.message

    if is_correct:
        new_level = maybe_level_up(db, user)
        msg = f"🎉 Correct! It was *{correct_song.artist} — {correct_song.title}*."
        if new_level:
            msg += f"\n\n⬆️ Level up! You are now *{new_level}*."
        await reply.reply_text(msg, parse_mode="Markdown", reply_markup=after_song_menu(session.mode))
    else:
        picked = db.get(Song, picked_song_id)
        await reply.reply_text(
            f"❌ Wrong. You picked *{picked.artist} — {picked.title}*.\n"
            f"The answer was *{correct_song.artist} — {correct_song.title}*.",
            parse_mode="Markdown",
            reply_markup=after_song_menu(session.mode),
        )


async def profile_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    db = SessionLocal()
    try:
        user = _get_user(db, update.effective_user.id)
        if not user:
            await query.edit_message_text("Please /start and register first.")
            return

        played, total = daily_progress(db, user)
        await query.edit_message_text(
            f"👤 *{user.username}*\n"
            f"📱 {user.phone or '—'}\n"
            f"🎯 Level: *{user.level}*\n"
            f"✅ Progress to next level: {user.level_correct_count}/3 correct\n"
            f"📅 Daily today: {played}/{total}",
            parse_mode="Markdown",
            reply_markup=main_menu(),
        )
    finally:
        db.close()
