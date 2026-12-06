"""Validated image upload helper: jpg/png/webp only, Pillow verification, 5 MB cap, random filenames."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
import secrets

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from .config import UPLOAD_DIR

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_IMAGE_FORMATS: dict[str, str] = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
}
REJECTED_CONTENT_TYPES = ("image/svg+xml", "text/html", "application/xhtml+xml")


async def save_validated_image(upload: UploadFile, prefix: str = "img") -> tuple[Path, str]:
    """
    Validate an uploaded image strictly:
    - Reject SVG/HTML explicitly
    - Enforce 5 MB max size
    - Verify real image bytes with Pillow (JPEG, PNG, WEBP only)
    - Ignore user filename and save with a random name
    Returns (saved_path, public_url).
    """
    ctype = (upload.content_type or "").split(";", 1)[0].strip().lower()
    if ctype in REJECTED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="SVG and HTML uploads are not allowed. Use JPG, PNG, or WEBP.")

    data = await upload.read(MAX_IMAGE_BYTES + 1)
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded image file is empty.")
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds the 5 MB upload size limit.")

    head = data[:512].lstrip().lower()
    if head.startswith(b"<svg") or head.startswith(b"<?xml") or head.startswith(b"<!doctype") or head.startswith(b"<html"):
        raise HTTPException(status_code=400, detail="SVG and HTML uploads are not allowed. Use JPG, PNG, or WEBP.")

    try:
        with Image.open(BytesIO(data)) as img:
            fmt = (img.format or "").upper()
            img.verify()
        # Re-open and decode pixels to ensure the entire stream is valid image data
        with Image.open(BytesIO(data)) as img2:
            img2.load()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail="Invalid image content. Only valid JPG, PNG, and WEBP images are allowed.",
        ) from exc

    ext = ALLOWED_IMAGE_FORMATS.get(fmt)
    if not ext:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported image format '{fmt}'. Only JPG, PNG, and WEBP are allowed.",
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = f"{prefix}_{secrets.token_hex(12)}{ext}"
    target = UPLOAD_DIR / safe_name
    target.write_bytes(data)
    return target, f"/uploads/{safe_name}"
