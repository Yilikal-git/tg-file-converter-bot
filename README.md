# Telegram File Converter Bot

A channel-gated Telegram bot that converts files without the user ever
leaving Telegram.

**Supported today**
| From | To |
|---|---|
| MP4 (video) | MP3, GIF |
| MP3 | WAV |
| WAV / M4A | MP3 |
| PNG | JPG |
| JPG / WEBP | PNG |

Images must be sent as a **file/document**, not through the photo picker —
Telegram recompresses photos sent that way, which defeats the point of a
lossless converter. The bot detects this and tells the user to resend it
correctly.

## How it works

- Users must be a member of a configured Telegram channel to use the bot.
  `/start` (and every file upload) checks membership via `getChatMember`
  and shows a **Join Channel** / **Check Access** prompt if they aren't.
- When a supported file is uploaded, the bot replies with inline buttons
  for the possible output formats. Tapping one downloads the file, runs
  the conversion, uploads the result, and deletes all temp files —
  success or failure.
- Video/audio conversions shell out to `ffmpeg`. Image conversions use
  Pillow. Both are wrapped so a failure is caught, logged, and turned into
  a clear message instead of crashing the bot.

## Project structure

```
tg-file-converter-bot/
├── bot.py                 # entry point: registers handlers, starts polling
├── config.py.example      # copy to config.py; config.py.example never has secrets
├── requirements.txt
├── .env.example           # copy to .env and fill in your real token/channel
├── converters/
│   ├── __init__.py        # shared ffmpeg runner + ConversionError
│   ├── video.py           # MP4 -> MP3 / GIF
│   ├── image.py           # PNG/JPG/WEBP conversions (Pillow)
│   └── audio.py           # MP3/WAV/M4A conversions
├── handlers/
│   ├── access.py          # membership check, /start, join/check-access flow
│   ├── video.py            # video upload -> format choice -> conversion
│   ├── image.py             # image upload -> format choice -> conversion
│   ├── audio.py             # audio upload -> format choice -> conversion
│   └── fallback.py          # unsupported files, compressed photos, error_handler
├── utils/
│   ├── files.py            # temp-file paths, guaranteed cleanup, size formatting
│   └── pending.py          # short-token store so callback_data stays under 64 bytes
└── temp/                    # scratch space for in-flight conversions (git-ignored)
```

**Why this layout?** `converters/` has zero Telegram-specific code — each
function just takes an input path and an output path. That means you can
unit test a converter without a bot, and you can add a brand-new file type
by adding one function to `converters/` and one small handler, without
touching anything else. `handlers/` mirrors that split on the Telegram
side: one file per file-type, all sharing the same "show buttons → resolve
callback → convert → cleanup" pattern via `utils/pending.py` and
`utils/files.py`.

## Setup

1. **Install ffmpeg** (required for video/audio; not a pip package):
   - Debian/Ubuntu: `sudo apt install ffmpeg`
   - macOS: `brew install ffmpeg`
   - Windows: download from [ffmpeg.org](https://ffmpeg.org/download.html) and add it to PATH

2. **Install Python dependencies:**
   ```bash
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure secrets:**
   ```bash
   cp config.py.example config.py
   cp .env.example .env
   ```
   Edit `.env` and fill in:
   - `BOT_TOKEN` — from [@BotFather](https://t.me/BotFather). **If you ever
     shared a token in a public place (chat, repo, etc.), revoke it in
     BotFather with `/revoke` and generate a new one — treat the old one
     as compromised.**
   - `CHANNEL_ID` — your channel's numeric ID (e.g. `-1001234567890`). The
     bot must be an **admin** of this channel to read membership status.
   - `JOIN_LINK` — the channel's public invite link.

4. **Run it:**
   ```bash
   python bot.py
   ```

## Notes & limitations

- The Bot API caps file **downloads** at 20 MB regardless of your server —
  this isn't configurable away, it's a Telegram-side limit for bots.
- Conversions run synchronously inside the handler; for heavy concurrent
  load, consider a task queue (e.g. `arq`, Celery) — out of scope for this
  version but the `converters/` functions are already side-effect-free and
  easy to move into a worker.
- Pending conversion state lives in memory (`user_data`) and is lost on
  restart, meaning a user has to resend the file to get their buttons back
  if the bot restarted first. Acceptable for a single-instance deployment.
