"""Screenshot processing: validation, OCR text extraction and QR-code decoding.

Uploaded bytes are validated by actually decoding them with Pillow (the client's
Content-Type is not trusted), size- and pixel-limited, and processed in memory.
"""
import io
import logging

import pytesseract
from PIL import Image, UnidentifiedImageError

from app.config import get_settings

log = logging.getLogger(__name__)
ALLOWED_FORMATS = {"PNG": "png", "JPEG": "jpg", "WEBP": "webp"}


class ImageRejected(ValueError):
    pass


class OcrUnavailable(RuntimeError):
    pass


def load_image(data: bytes) -> tuple[Image.Image, str]:
    s = get_settings()
    if len(data) > s.max_upload_mb * 1024 * 1024:
        raise ImageRejected(f"Image is larger than {s.max_upload_mb} MB")
    Image.MAX_IMAGE_PIXELS = s.max_image_pixels
    try:
        probe = Image.open(io.BytesIO(data))
        fmt = probe.format or ""
        probe.verify()
        img = Image.open(io.BytesIO(data))
        img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ImageRejected("File is not a valid image") from exc
    if fmt not in ALLOWED_FORMATS:
        raise ImageRejected("Only PNG, JPEG and WEBP images are supported")
    return img.convert("RGB"), ALLOWED_FORMATS[fmt]


def extract_text(img: Image.Image) -> str:
    try:
        return pytesseract.image_to_string(img, lang=get_settings().tesseract_lang, timeout=25).strip()
    except pytesseract.TesseractNotFoundError as exc:
        raise OcrUnavailable("OCR engine (Tesseract) is not installed on the server") from exc
    except RuntimeError as exc:  # pytesseract raises RuntimeError on timeout
        raise OcrUnavailable("OCR timed out") from exc


def decode_qr_urls(img: Image.Image) -> list[str]:
    """Return http(s) payloads from any QR codes in the image (best effort)."""
    try:
        import cv2
        import numpy as np
    except ImportError:  # pragma: no cover
        return []
    arr = np.array(img)[:, :, ::-1]  # RGB -> BGR
    detector = cv2.QRCodeDetector()
    payloads: list[str] = []
    try:
        ok, decoded, _, _ = detector.detectAndDecodeMulti(arr)
        if ok:
            payloads = [d for d in decoded if d]
    except cv2.error:
        log.debug("QR decode failed", exc_info=True)
    return [p for p in payloads if p.lower().startswith(("http://", "https://"))]
