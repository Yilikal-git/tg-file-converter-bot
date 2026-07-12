"""
Telegram callback_data is capped at 64 bytes, far too small to embed a
file_id plus target format. Instead we stash the pending conversion under
a short token in user_data and only put the token in callback_data.
"""

from __future__ import annotations

import uuid
from typing import Any

from telegram.ext import ContextTypes

_STORE_KEY = "pending_conversions"


def store_pending(context: ContextTypes.DEFAULT_TYPE, **data: Any) -> str:
    pending: dict[str, dict] = context.user_data.setdefault(_STORE_KEY, {})
    token = uuid.uuid4().hex[:12]
    pending[token] = data
    return token


def pop_pending(context: ContextTypes.DEFAULT_TYPE, token: str) -> dict | None:
    pending: dict[str, dict] = context.user_data.get(_STORE_KEY, {})
    return pending.pop(token, None)
