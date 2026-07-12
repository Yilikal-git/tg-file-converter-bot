"""Image conversions: PNG <-> JPG, WEBP -> JPG/PNG (via Pillow)."""

from __future__ import annotations

from PIL import Image

from converters import ConversionError


def convert_image(input_path: str, output_path: str) -> None:
    """
    Generic image converter. Output format is inferred from output_path's
    extension. Handles the JPEG-doesn't-support-transparency case by
    flattening onto a white background.
    """
    target_format = output_path.rsplit(".", 1)[-1].upper()
    target_format = "JPEG" if target_format == "JPG" else target_format

    try:
        with Image.open(input_path) as img:
            if target_format == "JPEG" and img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGBA")
                background = Image.new("RGB", img.size, (255, 255, 255))
                background.paste(img, mask=img.split()[-1])
                background.save(output_path, format="JPEG", quality=92)
            else:
                img.convert("RGB" if target_format == "JPEG" else img.mode).save(
                    output_path, format=target_format
                )
    except FileNotFoundError as exc:
        raise ConversionError("The uploaded image could not be read.") from exc
    except Exception as exc:  # Pillow raises many different error types
        raise ConversionError(f"Could not convert image: {exc}") from exc
