import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
AUDIO_DIR = DATA_DIR / "audio"
CACHE_DIR = BASE_DIR / "cache" / "audio"
SONGS_FILE = DATA_DIR / "songs.json"

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'songtop.db'}")

# Clip durations in seconds (3 → 5 → 8)
CLIP_DURATIONS = (3, 5, 8)

# Correct answers at current level before promoting to next level
CORRECT_TO_LEVEL_UP = 3

# Daily mode: number of songs per day
DAILY_SONG_COUNT = 5

LEVELS = ("easy", "medium", "hard", "impossible")
