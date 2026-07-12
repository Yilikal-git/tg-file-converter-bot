"""Audio handler: MP3/WAV/M4A documents (or Telegram Audio) -> MP3 or WAV."""

from __future__ import annotations

import logging
import os

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

import config
from converters import ConversionError
from converters.audio import convert_audio
from handlers.access import require_membership
from utils.files import human_size, temp_files
from utils.pending import pop_pending, store_pending

logger = logging.getLogger(__name__)

CALLBACK_PREFIX = "audio"
SUPPORTED_EXTENSIONS = {".mp3", ".wav", ".m4a"}


async def _handle_incoming(update: Update, context: ContextTypes.DEFAULT_TYPE, file_id: str, file_name: str, file_size: int | None) -> None:
    if not await require_membership(update, context):
        return

    _, ext = os.path.splitext(file_name or "")
    ext = ext.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        return

    if file_size and file_size > config.MAX_FILE_SIZE:
        await update.message.reply_text(
            f"❌ File too large ({human_size(file_size)}).\n\n"
            f"Please send a file under {human_size(config.MAX_FILE_SIZE)}."
        )
        return

    token = store_pending(context, file_id=file_id, source_ext=ext)

    options = [("MP3", "mp3"), ("WAV", "wav")]
    if ext == ".mp3":
        options = [("WAV", "wav")]
    elif ext in (".wav", ".m4a"):
        options = [("MP3", "mp3")]

    buttons = [
        InlineKeyboardButton(f"➡️ {label}", callback_data=f"{CALLBACK_PREFIX}:{token}:{value}")
        for label, value in options
    ]
    await update.message.reply_text(
        "What format would you like to convert this audio to?",
        reply_markup=InlineKeyboardMarkup([buttons]),
    )


async def handle_audio_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    document = update.message.document
    if document is None:
        return
    await _handle_incoming(update, context, document.file_id, document.file_name or "", document.file_size)


async def handle_audio_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    audio = update.message.audio
    if audio is None:
        return
    await _handle_incoming(update, context, audio.file_id, audio.file_name or "audio.mp3", audio.file_size)


async def handle_audio_choice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    _, token, target = query.data.split(":", 2)
    pending = pop_pending(context, token)

    if pending is None:
        await query.edit_message_text("⚠️ This conversion request expired. Please resend the audio.")
        return

    await query.edit_message_text(f"⏳ Converting to {target.upper()}...")

    source_ext = pending["source_ext"]
    target_ext = ".mp3" if target == "mp3" else ".wav"

    with temp_files(source_ext, target_ext) as (input_path, output_path):
        try:
            tg_file = await context.bot.get_file(pending["file_id"])
            await tg_file.download_to_drive(input_path)

            convert_audio(input_path, output_path)

            with open(output_path, "rb") as out_file:
                await context.bot.send_audio(
                    chat_id=query.message.chat_id,
                    audio=out_file,
                    caption="✅ Conversion complete!",
                )

        except ConversionError as exc:
            logger.warning("Audio conversion failed: %s", exc)
            await context.bot.send_message(query.message.chat_id, f"❌ {exc}")
        except Exception:
            logger.exception("Unexpected error converting audio for user %s", query.from_user.id)
            await context.bot.send_message(
                query.message.chat_id, "❌ Something went wrong. Please try again later."
            )
