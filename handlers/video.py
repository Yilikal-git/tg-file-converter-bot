"""Video message handler: MP4 -> MP3 or MP4 -> GIF, chosen via inline buttons."""

from __future__ import annotations

import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

import config
from converters import ConversionError
from converters.video import video_to_gif, video_to_mp3
from handlers.access import require_membership
from utils.files import human_size, temp_files
from utils.pending import pop_pending, store_pending

logger = logging.getLogger(__name__)

CALLBACK_PREFIX = "video"


async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await require_membership(update, context):
        return

    video = update.message.video
    if video is None:
        return

    if video.file_size and video.file_size > config.MAX_FILE_SIZE:
        await update.message.reply_text(
            f"❌ File too large ({human_size(video.file_size)}).\n\n"
            f"Telegram bots can only process files up to "
            f"{human_size(config.MAX_FILE_SIZE)}.\n"
            "Please send a shorter or compressed video."
        )
        return

    token = store_pending(context, file_id=video.file_id)
    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🎧 To MP3", callback_data=f"{CALLBACK_PREFIX}:{token}:mp3"),
                InlineKeyboardButton("🖼 To GIF", callback_data=f"{CALLBACK_PREFIX}:{token}:gif"),
            ]
        ]
    )
    await update.message.reply_text("What would you like to convert this video to?", reply_markup=keyboard)


async def handle_video_choice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    _, token, target = query.data.split(":", 2)
    pending = pop_pending(context, token)

    if pending is None:
        await query.edit_message_text("⚠️ This conversion request expired. Please resend the video.")
        return

    await query.edit_message_text(f"⏳ Downloading & converting to {target.upper()}...")

    extension = ".mp3" if target == "mp3" else ".gif"
    with temp_files(".mp4", extension) as (input_path, output_path):
        try:
            tg_file = await context.bot.get_file(pending["file_id"])
            await tg_file.download_to_drive(input_path)

            if target == "mp3":
                video_to_mp3(input_path, output_path)
            else:
                video_to_gif(input_path, output_path)

            with open(output_path, "rb") as out_file:
                if target == "mp3":
                    await context.bot.send_audio(
                        chat_id=query.message.chat_id,
                        audio=out_file,
                        caption="✅ Conversion complete!",
                    )
                else:
                    await context.bot.send_animation(
                        chat_id=query.message.chat_id,
                        animation=out_file,
                        caption="✅ Conversion complete!",
                    )

        except ConversionError as exc:
            logger.warning("Video conversion failed: %s", exc)
            await context.bot.send_message(query.message.chat_id, f"❌ {exc}")
        except Exception:
            logger.exception("Unexpected error converting video for user %s", query.from_user.id)
            await context.bot.send_message(
                query.message.chat_id, "❌ Something went wrong. Please try again later."
            )
