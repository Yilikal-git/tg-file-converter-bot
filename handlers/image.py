"""Image handler: PNG/JPG/WEBP documents -> PNG or JPG, chosen via inline buttons.

Note: Telegram compresses images sent as "Photo". To preserve quality and
the original format, we only act on images sent as Document/File.
"""

from __future__ import annotations

import logging
import os

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

import config
from converters import ConversionError
from converters.image import convert_image
from handlers.access import require_membership
from utils.files import human_size, temp_files
from utils.pending import pop_pending, store_pending

logger = logging.getLogger(__name__)

CALLBACK_PREFIX = "image"
SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


async def handle_image_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await require_membership(update, context):
        return

    document = update.message.document
    if document is None:
        return

    _, ext = os.path.splitext(document.file_name or "")
    ext = ext.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        return  # not an image we handle; let it fall through silently

    if document.file_size and document.file_size > config.MAX_FILE_SIZE:
        await update.message.reply_text(
            f"❌ File too large ({human_size(document.file_size)}).\n\n"
            f"Please send a file under {human_size(config.MAX_FILE_SIZE)}."
        )
        return

    token = store_pending(context, file_id=document.file_id, source_ext=ext)

    # Offer the two formats that make sense (skip converting to itself)
    options = [("PNG", "png"), ("JPG", "jpg")]
    if ext == ".png":
        options = [("JPG", "jpg")]
    elif ext in (".jpg", ".jpeg"):
        options = [("PNG", "png")]

    buttons = [
        InlineKeyboardButton(f"➡️ {label}", callback_data=f"{CALLBACK_PREFIX}:{token}:{value}")
        for label, value in options
    ]
    await update.message.reply_text(
        "What format would you like to convert this image to?",
        reply_markup=InlineKeyboardMarkup([buttons]),
    )


async def handle_image_choice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    _, token, target = query.data.split(":", 2)
    pending = pop_pending(context, token)

    if pending is None:
        await query.edit_message_text("⚠️ This conversion request expired. Please resend the image.")
        return

    await query.edit_message_text(f"⏳ Converting to {target.upper()}...")

    source_ext = pending["source_ext"]
    target_ext = ".jpg" if target == "jpg" else ".png"

    with temp_files(source_ext, target_ext) as (input_path, output_path):
        try:
            tg_file = await context.bot.get_file(pending["file_id"])
            await tg_file.download_to_drive(input_path)

            convert_image(input_path, output_path)

            with open(output_path, "rb") as out_file:
                await context.bot.send_document(
                    chat_id=query.message.chat_id,
                    document=out_file,
                    filename=f"converted{target_ext}",
                    caption="✅ Conversion complete!",
                )

        except ConversionError as exc:
            logger.warning("Image conversion failed: %s", exc)
            await context.bot.send_message(query.message.chat_id, f"❌ {exc}")
        except Exception:
            logger.exception("Unexpected error converting image for user %s", query.from_user.id)
            await context.bot.send_message(
                query.message.chat_id, "❌ Something went wrong. Please try again later."
            )
