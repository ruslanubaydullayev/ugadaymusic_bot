import random
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from config import DAILY_SONG_COUNT
from db.models import GameMode, GameSession, Song, User
from services.songs import pick_random_song


from utils.log import step


def get_active_session(db: Session, user: User) -> GameSession | None:
    return db.scalar(
        select(GameSession).where(
            GameSession.user_id == user.id,
            GameSession.active == True,  # noqa: E712
            GameSession.answered == False,  # noqa: E712
        )
    )


def _daily_song_ids(db: Session, user: User, today: date) -> list[int]:
    stmt = (
        select(GameSession.song_id)
        .where(
            GameSession.user_id == user.id,
            GameSession.mode == GameMode.DAILY.value,
            GameSession.daily_date == today,
        )
        .order_by(GameSession.daily_index)
    )
    return list(db.scalars(stmt))


def start_game(db: Session, user: User, mode: GameMode) -> GameSession | None:
    step("game", "Starting new round", user_id=user.id, mode=mode.value, level=user.level)

    # Close any stale active sessions
    for stale in db.scalars(
        select(GameSession).where(
            GameSession.user_id == user.id,
            GameSession.active == True,  # noqa: E712
        )
    ):
        stale.active = False

    today = date.today()

    if mode == GameMode.DAILY:
        existing = _daily_song_ids(db, user, today)
        if len(existing) >= DAILY_SONG_COUNT:
            return None

        exclude = set(existing)
        song = pick_random_song(db, user, exclude_ids=exclude)
        if not song:
            step("game", "No daily songs left for level", level=user.level)
            return None

        step("game", "Picked daily song", song_id=song.id, title=song.title, artist=song.artist)

        session = GameSession(
            user_id=user.id,
            mode=mode.value,
            song_id=song.id,
            clip_index=0,
            daily_date=today,
            daily_index=len(existing),
        )
    else:
        song = pick_random_song(db, user)
        if not song:
            step("game", "No classic songs left for level", level=user.level)
            return None

        step("game", "Picked classic song", song_id=song.id, title=song.title, artist=song.artist)

        session = GameSession(
            user_id=user.id,
            mode=mode.value,
            song_id=song.id,
            clip_index=0,
        )

    db.add(session)
    db.commit()
    db.refresh(session)
    step("game", "Session created", session_id=session.id, song_id=session.song_id)
    return session


def daily_progress(db: Session, user: User) -> tuple[int, int]:
    today = date.today()
    played = len(_daily_song_ids(db, user, today))
    return played, DAILY_SONG_COUNT


def extend_clip(session: GameSession) -> bool:
    """Advance to next clip duration. Returns False if already at max."""
    if session.clip_index >= 2:
        return False
    session.clip_index += 1
    return True
