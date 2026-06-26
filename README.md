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
  "level": "easy"
}
```

**Levels:** `easy`, `medium`, `hard`, `impossible`

On startup the bot syncs this file into SQLite. You can add as many songs as you want per level.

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
