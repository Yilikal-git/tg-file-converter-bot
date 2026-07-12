"""Fallbacks for unsupported files and generic errors."""

from __future__ import annotations

import logging
import os

from telegram import Update
from telegram.ext import ContextTypes

from handlers.access import require_membership
from handlers.audio import SUPPORTED_EXTENSIONS as AUDIO_EXTENSIONS
from handlers.image import SUPPORTED_EXTENSIONS as IMAGE_EXTENSIONS

logger = logging.getLogger(__name__)

SUPPORTED_SUMMARY = (
    "🎬 Video (.mp4) → MP3 or GIF\n"
    "🎵 Audio (.mp3 / .wav / .m4a) → MP3 or WAV\n"
    "🖼 Image (.png / .jpg / .webp, sent as a *file*, not a photo) → PNG or JPG"
)


async def handle_unsupported_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Catches any document that wasn't claimed by the image/audio handlers."""
    if not await require_membership(update, context):
        return

    document = update.message.document
    _, ext = os.path.splitext(document.file_name or "") if document else ("", "")
    ext = ext.lower()

    if ext in AUDIO_EXTENSIONS or ext in IMAGE_EXTENSIONS:
        return  # already handled elsewhere

    await update.message.reply_text(
        f"🤔 I don't know how to convert `{ext or 'this file type'}` yet.\n\n"
        f"Supported right now:\n{SUPPORTED_SUMMARY}",
        parse_mode="Markdown",
    )


async def handle_compressed_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Telegram compresses images sent via the photo picker, so we can't
    losslessly convert them. Ask the user to resend as a file instead."""
    if not await require_membership(update, context):
        return

    await update.message.reply_text(
        "📎 That looks like a compressed photo. To convert it losslessly, "
        "please resend it as a *file/document* (in Telegram: attach → File, "
        "not the photo picker).",
        parse_mode="Markdown",
    )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("Unhandled exception while processing update: %s", update, exc_info=context.error)
