"""Video conversions: MP4 -> MP3, MP4 -> GIF."""

from __future__ import annotations

from converters import run_ffmpeg


def video_to_mp3(input_path: str, output_path: str) -> None:
    run_ffmpeg(
        [
            "-i", input_path,
            "-vn",                 # drop video stream
            "-acodec", "libmp3lame",
            "-q:a", "2",           # good quality VBR
            output_path,
        ]
    )


def video_to_gif(input_path: str, output_path: str, fps: int = 12, width: int = 480) -> None:
    """
    Two-pass palette conversion. This is noticeably better quality than a
    single-pass GIF and keeps file sizes reasonable.
    """
    palette_path = f"{output_path}.palette.png"
    try:
        run_ffmpeg(
            [
                "-i", input_path,
                "-vf", f"fps={fps},scale={width}:-1:flags=lanczos,palettegen",
                palette_path,
            ]
        )
        run_ffmpeg(
            [
                "-i", input_path,
                "-i", palette_path,
                "-lavfi", f"fps={fps},scale={width}:-1:flags=lanczos[x];[x][1:v]paletteuse",
                output_path,
            ]
        )
    finally:
        import os
        if os.path.exists(palette_path):
            os.remove(palette_path)
