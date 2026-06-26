import hashlib
import logging
from pathlib import Path

import httpx
from pydub import AudioSegment

from config import CACHE_DIR, CLIP_DURATIONS

logger = logging.getLogger(__name__)


def _url_hash(url: str) -> str:
    return hashlib.sha256(url.encode()).hexdigest()[:16]


def _full_path(url: str) -> Path:
    return CACHE_DIR / f"{_url_hash(url)}.mp3"


def _clip_path(url: str, seconds: int) -> Path:
    return CACHE_DIR / f"{_url_hash(url)}_{seconds}s.mp3"


async def download_song(url: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    dest = _full_path(url)

    if dest.exists():
        return dest

    async with httpx.AsyncClient(follow_redirects=True, timeout=60) as client:
        response = await client.get(url)
        response.raise_for_status()
        dest.write_bytes(response.content)

    logger.info("Downloaded %s -> %s", url, dest)
    return dest


def ensure_clip(full_file: Path, url: str, seconds: int) -> Path:
    clip = _clip_path(url, seconds)
    if clip.exists():
        return clip

    audio = AudioSegment.from_file(full_file)
    trimmed = audio[: seconds * 1000]
    trimmed.export(clip, format="mp3")
    logger.info("Created %ss clip: %s", seconds, clip)
    return clip


async def get_clip(url: str, clip_index: int) -> Path:
    """Return audio clip file for the given clip stage (0=3s, 1=5s, 2=8s)."""
    clip_index = max(0, min(clip_index, len(CLIP_DURATIONS) - 1))
    seconds = CLIP_DURATIONS[clip_index]

    full_file = await download_song(url)
    return ensure_clip(full_file, url, seconds)
