# SongTop

Telegram bot — guess Uzbek songs from short audio clips.

## Setup

1. **Install ffmpeg** (required for audio trimming):

   ```bash
   brew install ffmpeg   # macOS
   ```

2. **Create virtualenv and install deps**:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure bot token**:

   ```bash
   cp .env.example .env
   # Edit .env and set BOT_TOKEN=...
   ```

4. **Add songs** to `data/songs.json` (see below).

5. **Run**:

   ```bash
   python main.py
   ```

## Adding songs

Edit `data/songs.json`. Each entry:

```json
{
  "title": "Vatan",
  "artist": "Ummon",
  "url": "https://uzhits.net/upload/files/2015-03/ummon-vatan_(uzhits.net).mp3",
  "file": "data/audio/ummon-vatan.mp3",
  "level": "easy"
}
```

- **`file`** (recommended for PythonAnywhere) — local MP3 on the server. Bot uses this first.
- **`url`** — fallback; downloaded at runtime if `file` is missing.

**Levels:** `easy`, `medium`, `hard`, `impossible`

### PythonAnywhere: upload MP3s (required)

PythonAnywhere **blocks downloads from uzhits.net** (proxy 403). On your laptop:

```bash
python scripts/download_songs.py
```

This downloads all songs to `data/audio/` and updates `songs.json` with `"file"` paths.

Then upload to PythonAnywhere:
- `data/audio/` (all MP3 files)
- updated `data/songs.json`

On startup the bot syncs JSON into SQLite.

## Logs

Terminal output uses clear tags:

```
2025-06-26 12:00:00 | INFO    | [BOOT] Starting SongTop bot
2025-06-26 12:00:01 | INFO    | [GAME] User chose game mode | user=tg_id=123 @name | mode=daily
2025-06-26 12:00:02 | INFO    | [AUDIO] Using local file | path=data/audio/ummon-vatan.mp3
2025-06-26 12:00:03 | INFO    | [TELEGRAM] Audio clip sent | user=tg_id=123 @name
```

## User flow

1. `/start` → share phone (optional) → set username
2. Choose **Daily** (5 songs/day) or **Classic** (endless)
3. Hear a 3s clip → type artist or song name
4. Multiple matches → pick from button list
5. **More time** → 5s clip (+2s), then 8s (+3s)
6. **Skip** → reveal answer, next song

## Difficulty progression

- Every user starts at **easy**
- After **3 correct** answers at the current level → promoted to next level
- Order: easy → medium → hard → impossible

## Project layout

```
data/songs.json     ← your static song catalog (edit this)
cache/audio/        ← downloaded MP3s and trimmed clips (auto)
songtop.db          ← SQLite database (auto)
bot/handlers/       ← Telegram handlers
services/           ← audio download, game logic, search
```
