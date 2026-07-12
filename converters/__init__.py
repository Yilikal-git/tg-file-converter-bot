"""Shared conversion helpers used by the video/image/audio converters."""

from __future__ import annotations

import logging
import shutil
import subprocess

import config

logger = logging.getLogger(__name__)


class ConversionError(Exception):
    """Raised whenever a conversion fails for any reason (bad input, ffmpeg
    error, missing binary, timeout, etc). Handlers catch this and turn it
    into a friendly Telegram message."""


def ensure_ffmpeg_available() -> None:
    if shutil.which("ffmpeg") is None:
        raise ConversionError(
            "ffmpeg is not installed on this server. "
            "Install it with 'apt install ffmpeg' (Linux) or see ffmpeg.org."
        )


def run_ffmpeg(args: list[str]) -> None:
    """
    Run ffmpeg with the given arguments (excluding the 'ffmpeg' executable
    itself). Raises ConversionError on any failure.
    """
    ensure_ffmpeg_available()
    command = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args]

    try:
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
            timeout=config.CONVERSION_TIMEOUT,
        )
        if result.stderr:
            logger.debug("ffmpeg stderr: %s", result.stderr.strip())

    except subprocess.TimeoutExpired as exc:
        logger.error("ffmpeg timed out: %s", exc)
        raise ConversionError("The conversion took too long and was cancelled.") from exc

    except subprocess.CalledProcessError as exc:
        logger.error("ffmpeg failed (%s): %s", exc.returncode, exc.stderr)
        raise ConversionError("ffmpeg could not convert this file.") from exc
