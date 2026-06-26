import json
import logging
from difflib import SequenceMatcher

from sqlalchemy import select
from sqlalchemy.orm import Session

from config import CORRECT_TO_LEVEL_UP, LEVELS, SONGS_FILE
from db.models import PlayedSong, Song, User

logger = logging.getLogger(__name__)


def sync_songs_from_json(db: Session) -> int:
    """Load songs from data/songs.json into the database."""
    if not SONGS_FILE.exists():
        logger.warning("Songs file not found: %s", SONGS_FILE)
        return 0

    with open(SONGS_FILE, encoding="utf-8") as f:
        entries = json.load(f)

    added = 0
    for entry in entries:
        level = entry.get("level", "easy").lower()
        if level not in LEVELS:
            logger.warning("Skipping song with invalid level %r: %s", level, entry)
            continue

        existing = db.scalar(select(Song).where(Song.url == entry["url"]))
        if existing:
            existing.title = entry["title"]
            existing.artist = entry["artist"]
            existing.level = level
            continue

        db.add(
            Song(
                title=entry["title"],
                artist=entry["artist"],
                url=entry["url"],
                level=level,
            )
        )
        added += 1

    db.commit()
    return added


def _similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()


def search_songs(db: Session, query: str, level: str | None = None, limit: int = 10) -> list[Song]:
    q = query.lower().strip()
    stmt = select(Song)
    if level:
        stmt = stmt.where(Song.level == level)
    songs = list(db.scalars(stmt))

    scored: list[tuple[float, Song]] = []
    for song in songs:
        title_score = _similarity(q, song.title)
        artist_score = _similarity(q, song.artist)
        combined = max(title_score, artist_score)
        if q in song.title.lower() or q in song.artist.lower():
            combined = max(combined, 0.75)
        if combined >= 0.45:
            scored.append((combined, song))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [song for _, song in scored[:limit]]


def pick_random_song(db: Session, user: User, exclude_ids: set[int] | None = None) -> Song | None:
    exclude_ids = exclude_ids or set()
    stmt = select(Song).where(Song.level == user.level)
    candidates = [s for s in db.scalars(stmt) if s.id not in exclude_ids]
    if not candidates:
        return None

    import random

    return random.choice(candidates)


def record_play(db: Session, user_id: int, song_id: int, *, correct: bool = False, skipped: bool = False) -> None:
    db.add(PlayedSong(user_id=user_id, song_id=song_id, correct=correct, skipped=skipped))
    db.commit()


def maybe_level_up(db: Session, user: User) -> str | None:
    """Promote user if they reached the threshold. Returns new level or None."""
    user.level_correct_count += 1
    current_idx = LEVELS.index(user.level)

    if user.level_correct_count < CORRECT_TO_LEVEL_UP or current_idx >= len(LEVELS) - 1:
        db.commit()
        return None

    user.level = LEVELS[current_idx + 1]
    user.level_correct_count = 0
    db.commit()
    return user.level
