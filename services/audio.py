import hashlib
import shutil
from pathlib import Path

import httpx
from pydub import AudioSegment

from config import BASE_DIR, CACHE_DIR, CLIP_DURATIONS
from db.models import Song
from utils.log import error, step, warn

DOWNLOAD_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
    "Referer": "https://uzhits.net/",
}


class AudioError(Exception):
    """Could not prepare audio clip for a song."""


def _song_key(song: Song) -> str:
    source = song.local_file or song.url
    return hashlib.sha256(source.encode()).hexdigest()[:16]


def _full_path(song: Song) -> Path:
    return CACHE_DIR / f"{_song_key(song)}.mp3"


def _clip_path(song: Song, seconds: int) -> Path:
    return CACHE_DIR / f"{_song_key(song)}_{seconds}s.mp3"


def _resolve_local_file(local_file: str) -> Path:
    path = Path(local_file)
    if not path.is_absolute():
        path = BASE_DIR / path
    return path


async def _download_from_url(url: str, dest: Path) -> None:
    step("audio", "Downloading song from URL", url=url, dest=str(dest))

    try:
        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=60,
            headers=DOWNLOAD_HEADERS,
            trust_env=False,
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            dest.write_bytes(response.content)
    except httpx.ProxyError as exc:
        error(
            "audio",
            "Download blocked by server proxy (common on PythonAnywhere)",
            url=url,
            reason=str(exc),
        )
        raise AudioError(
            "Cannot download song from uzhits.net on this server. "
            "Upload MP3 files to data/audio/ and set the \"file\" field in songs.json."
        ) from exc
    except httpx.HTTPStatusError as exc:
        error("audio", "Download failed with HTTP error", url=url, status=exc.response.status_code)
        raise AudioError(f"Song download failed (HTTP {exc.response.status_code}).") from exc
    except httpx.HTTPError as exc:
        error("audio", "Download failed", url=url, reason=str(exc))
        raise AudioError("Song download failed. Check server internet access.") from exc

    step("audio", "Download complete", url=url, bytes=dest.stat().st_size)


async def get_full_audio(song: Song) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    dest = _full_path(song)

    if dest.exists():
        step("audio", "Using cached full song", song=f"{song.artist} - {song.title}", path=str(dest))
        return dest

    if song.local_file:
        local_path = _resolve_local_file(song.local_file)
        step("audio", "Checking local file", path=str(local_path))
        if local_path.exists():
            shutil.copy2(local_path, dest)
            step("audio", "Copied local file to cache", source=str(local_path), dest=str(dest))
            return dest
        warn("audio", "Local file missing", path=str(local_path))

    if song.url.startswith("http"):
        await _download_from_url(song.url, dest)
        return dest

    raise AudioError(
        f"No audio source for '{song.artist} - {song.title}'. "
        "Add a local \"file\" in songs.json or a working URL."
    )


def ensure_clip(full_file: Path, song: Song, seconds: int) -> Path:
    clip = _clip_path(song, seconds)
    if clip.exists():
        step("audio", "Using cached clip", seconds=seconds, path=str(clip))
        return clip

    step("audio", "Creating clip with ffmpeg/pydub", seconds=seconds, source=str(full_file))
    try:
        audio = AudioSegment.from_file(full_file)
        trimmed = audio[: seconds * 1000]
        trimmed.export(clip, format="mp3")
    except Exception as exc:
        error("audio", "Clip creation failed", song=f"{song.artist} - {song.title}", reason=str(exc))
        raise AudioError(
            "Could not cut audio clip. Is ffmpeg installed? Run: sudo apt-get install ffmpeg"
        ) from exc

    step("audio", "Clip ready", seconds=seconds, path=str(clip), bytes=clip.stat().st_size)
    return clip


async def get_clip(song: Song, clip_index: int) -> Path:
    clip_index = max(0, min(clip_index, len(CLIP_DURATIONS) - 1))
    seconds = CLIP_DURATIONS[clip_index]

    step(
        "audio",
        "Preparing clip",
        song=f"{song.artist} - {song.title}",
        seconds=seconds,
        clip_index=clip_index,
    )

    full_file = await get_full_audio(song)
    return ensure_clip(full_file, song, seconds)
