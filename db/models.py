from datetime import date, datetime
from enum import Enum

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, UniqueConstraint, create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

from config import DATABASE_URL


class Base(DeclarativeBase):
    pass


class GameMode(str, Enum):
    DAILY = "daily"
    CLASSIC = "classic"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(unique=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(32))
    username: Mapped[str | None] = mapped_column(String(64))
    level: Mapped[str] = mapped_column(String(16), default="easy")
    level_correct_count: Mapped[int] = mapped_column(Integer, default=0)
    registered: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    sessions: Mapped[list["GameSession"]] = relationship(back_populates="user")


class Song(Base):
    __tablename__ = "songs"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(256))
    artist: Mapped[str] = mapped_column(String(256))
    url: Mapped[str] = mapped_column(String(512), unique=True)
    local_file: Mapped[str | None] = mapped_column(String(512))
    level: Mapped[str] = mapped_column(String(16), index=True)

    __table_args__ = (UniqueConstraint("title", "artist", name="uq_song_title_artist"),)


class GameSession(Base):
    __tablename__ = "game_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    mode: Mapped[str] = mapped_column(String(16))
    song_id: Mapped[int] = mapped_column(ForeignKey("songs.id"))
    clip_index: Mapped[int] = mapped_column(Integer, default=0)
    daily_date: Mapped[date | None] = mapped_column(Date)
    daily_index: Mapped[int | None] = mapped_column(Integer)
    active: Mapped[bool] = mapped_column(default=True)
    answered: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="sessions")
    song: Mapped["Song"] = relationship()


class PlayedSong(Base):
    __tablename__ = "played_songs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    song_id: Mapped[int] = mapped_column(ForeignKey("songs.id"))
    correct: Mapped[bool] = mapped_column(default=False)
    skipped: Mapped[bool] = mapped_column(default=False)
    played_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def init_db() -> None:
    Base.metadata.create_all(engine)
    _migrate()


def _migrate() -> None:
    """Add new columns to existing SQLite databases."""
    with engine.connect() as conn:
        try:
            conn.execute(text("ALTER TABLE songs ADD COLUMN local_file VARCHAR(512)"))
            conn.commit()
        except OperationalError:
            pass
