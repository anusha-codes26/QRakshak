"""Validate and decode QR codes from image bytes without saving uploads."""

from io import BytesIO

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError

MAX_IMAGE_PIXELS = 20_000_000
ALLOWED_IMAGE_FORMATS = {"PNG", "JPEG"}


class ImageValidationError(ValueError):
    """Raised when an upload is not a supported, readable image."""


class NoQRCodeError(ValueError):
    """Raised when a valid image contains no decodable QR code."""


def decode_qr(image_bytes: bytes) -> str:
    """Decode one QR payload using OpenCV; input stays in memory."""
    if not image_bytes:
        raise ImageValidationError("The uploaded image is empty.")
    try:
        with Image.open(BytesIO(image_bytes)) as image:
            if image.format not in ALLOWED_IMAGE_FORMATS:
                raise ImageValidationError("Use a PNG, JPG, or JPEG image.")
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise ImageValidationError("That image has too many pixels to process safely.")
            image.verify()
    except ImageValidationError:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning, UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError("We couldn't read that image. Try a clear PNG or JPG file.") from exc

    pixels = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    if pixels is None:
        raise ImageValidationError("We couldn't read that image. Try a clear PNG or JPG file.")

    detector = cv2.QRCodeDetector()
    decoded, points, _straight = detector.detectAndDecode(pixels)
    if points is None or not decoded:
        raise NoQRCodeError("No readable QR code was found. Try a sharper, well-lit image.")
    return decoded.strip()
