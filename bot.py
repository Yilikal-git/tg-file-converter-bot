"""
Telegram File Converter Bot - entry point.

Wires up config, logging, and all handlers, then starts polling.
All actual conversion logic lives in converters/, and all Telegram
message/callback handling lives in handlers/ - this file just registers
everything.
"""

from __future__ import annotations

import logging
import os

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

import config
from handlers.access import check_access_callback, start
from handlers.audio import handle_audio_choice, handle_audio_document, handle_audio_message
from handlers.fallback import error_handler, handle_compressed_photo, handle_unsupported_document
from handlers.image import handle_image_choice, handle_image_document
from handlers.video import handle_video, handle_video_choice

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
# Keep the HTTP client library quiet unless something goes wrong.
logging.getLogger("httpx").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)


def build_application():
    os.makedirs(config.TEMP_DIR, exist_ok=True)

    app = ApplicationBuilder().token(config.BOT_TOKEN).build()

    # --- Commands ---
    app.add_handler(CommandHandler("start", start))

    # --- Callback queries (inline button presses) ---
    app.add_handler(CallbackQueryHandler(check_access_callback, pattern=r"^check_access$"))
    app.add_handler(CallbackQueryHandler(handle_video_choice, pattern=r"^video:"))
    app.add_handler(CallbackQueryHandler(handle_image_choice, pattern=r"^image:"))
    app.add_handler(CallbackQueryHandler(handle_audio_choice, pattern=r"^audio:"))

    # --- Incoming files ---
    app.add_handler(MessageHandler(filters.VIDEO, handle_video))
    app.add_handler(MessageHandler(filters.AUDIO, handle_audio_message))
    app.add_handler(MessageHandler(filters.Document.IMAGE, handle_image_document))
    app.add_handler(MessageHandler(filters.Document.AUDIO, handle_audio_document))
    app.add_handler(MessageHandler(filters.PHOTO, handle_compressed_photo))
    # Anything else sent as a document (unsupported types) - must be
    # registered after the specific document handlers above.
    app.add_handler(MessageHandler(filters.Document.ALL, handle_unsupported_document))

    app.add_error_handler(error_handler)

    return app


def main() -> None:
    app = build_application()
    logger.info("Bot is starting (polling)...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
