"""Small helpers for temp-file management shared by every converter/handler."""

from __future__ import annotations

import os
import uuid
from contextlib import contextmanager
from typing import Iterator

import config


def new_temp_path(extension: str) -> str:
    """Build a unique path inside TEMP_DIR for the given extension (e.g. '.mp3')."""
    if not extension.startswith("."):
        extension = f".{extension}"
    filename = f"{uuid.uuid4().hex}{extension}"
    return os.path.join(config.TEMP_DIR, filename)


def safe_remove(*paths: str | None) -> None:
    """Delete files if they exist, never raising."""
    for path in paths:
        if not path:
            continue
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError:
            # Best-effort cleanup only; a failed delete shouldn't crash the bot.
            pass


@contextmanager
def temp_files(*extensions: str) -> Iterator[tuple[str, ...]]:
    """
    Context manager that hands back N unique temp paths (one per extension)
    and guarantees they're deleted afterwards, even if conversion raises.

    Usage:
        with temp_files(".mp4", ".mp3") as (input_path, output_path):
            ...
    """
    paths = tuple(new_temp_path(ext) for ext in extensions)
    try:
        yield paths
    finally:
        safe_remove(*paths)


def human_size(num_bytes: int) -> str:
    """Format a byte count as a human-readable size, e.g. '4.32 MB'."""
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.2f} {unit}" if unit != "B" else f"{int(size)} {unit}"
        size /= 1024
    return f"{size:.2f} TB"
