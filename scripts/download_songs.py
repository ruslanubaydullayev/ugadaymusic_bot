#!/usr/bin/env python3
"""Download all songs from songs.json to data/audio/ (run on your laptop, then upload to server)."""

import json
import re
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
SONGS_FILE = ROOT / "data" / "songs.json"
AUDIO_DIR = ROOT / "data" / "audio"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Referer": "https://uzhits.net/",
}


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"[-\s]+", "-", text)


def main() -> None:
    if not SONGS_FILE.exists():
        print(f"Missing {SONGS_FILE}")
        sys.exit(1)

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    songs = json.loads(SONGS_FILE.read_text(encoding="utf-8"))
    updated = False

    with httpx.Client(follow_redirects=True, timeout=60, headers=HEADERS) as client:
        for song in songs:
            if song.get("file"):
                print(f"SKIP (already has file): {song['artist']} - {song['title']}")
                continue

            url = song.get("url", "")
            if not url.startswith("http"):
                print(f"SKIP (no url): {song['artist']} - {song['title']}")
                continue

            filename = f"{slugify(song['artist'])}-{slugify(song['title'])}.mp3"
            local_path = AUDIO_DIR / filename
            rel_path = f"data/audio/{filename}"

            print(f"Downloading: {song['artist']} - {song['title']}")
            response = client.get(url)
            response.raise_for_status()
            local_path.write_bytes(response.content)
            song["file"] = rel_path
            updated = True
            print(f"  -> {rel_path} ({local_path.stat().st_size} bytes)")

    if updated:
        SONGS_FILE.write_text(json.dumps(songs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nUpdated {SONGS_FILE} with local file paths.")
        print("Upload data/audio/ folder to PythonAnywhere together with the project.")
    else:
        print("\nNothing to download.")


if __name__ == "__main__":
    main()
