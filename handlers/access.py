"""Channel-membership gate: /start, the join/check-access flow."""

from __future__ import annotations

import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.error import TelegramError
from telegram.ext import ContextTypes

import config

logger = logging.getLogger(__name__)

_MEMBER_STATUSES = {"member", "administrator", "creator"}


async def is_user_member(bot, user_id: int) -> bool:
    """Return True if user_id is currently a member of CHANNEL_ID."""
    try:
        member = await bot.get_chat_member(chat_id=config.CHANNEL_ID, user_id=user_id)
        logger.info("Membership check: user=%s status=%s", user_id, member.status)
        return member.status in _MEMBER_STATUSES
    except TelegramError as exc:
        # Covers BadRequest ("user not found" if they never started a DM
        # with the bot's channel context), Forbidden (bot kicked/not admin),
        # and any transient network/API error.
        logger.warning("Membership check failed for user %s: %s", user_id, exc)
        return False


def _access_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("📢 Join Channel", url=config.JOIN_LINK)],
            [InlineKeyboardButton("🔄 Check Access", callback_data="check_access")],
        ]
    )


async def deny_access(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "👋 To use this file converter, please stay subscribed to our "
        "update channel.\n\nOnce you join, tap *Check Access* and then "
        "send your file.",
        reply_markup=_access_keyboard(),
        parse_mode=ParseMode.MARKDOWN,
    )


async def require_membership(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Helper for other handlers: checks membership and sends the deny
    message if needed. Returns True if the user is allowed to proceed."""
    user_id = update.effective_user.id
    if await is_user_member(context.bot, user_id):
        return True
    await deny_access(update, context)
    return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await require_membership(update, context):
        return

    await update.message.reply_text(
        "✅ Access confirmed!\n\n"
        "Send me a file to convert. Supported today:\n"
        "🎬 Video → MP3 or GIF\n"
        "🎵 Audio → MP3 / WAV\n"
        "🖼 Image → PNG / JPG\n\n"
        "Files must be under 20 MB (a Telegram Bot API limit)."
    )


async def check_access_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    if await is_user_member(context.bot, query.from_user.id):
        await query.edit_message_text("✅ Access confirmed!\n\nSend your file to start converting.")
    else:
        await query.edit_message_text(
            "❌ Access not active yet.\n\nJoin the channel and try again.",
            reply_markup=_access_keyboard(),
        )
