"""Audio conversions: MP3 <-> WAV, M4A -> MP3."""

from __future__ import annotations

from converters import run_ffmpeg

# codec to use for each output extension
_AUDIO_CODECS = {
    ".mp3": ["-acodec", "libmp3lame", "-q:a", "2"],
    ".wav": ["-acodec", "pcm_s16le"],
}


def convert_audio(input_path: str, output_path: str) -> None:
    """
    Generic audio converter. The output format is inferred from
    output_path's extension (.mp3 or .wav).
    """
    ext = "." + output_path.rsplit(".", 1)[-1].lower()
    codec_args = _AUDIO_CODECS.get(ext, [])  # let ffmpeg guess if unlisted
    run_ffmpeg(["-i", input_path, *codec_args, output_path])
