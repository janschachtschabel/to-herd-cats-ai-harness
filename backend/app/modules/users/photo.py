"""A person's picture as we keep it: a small JPEG without metadata (`core/jpeg.py`; pure).
The browser cuts and scales the picture before it sends it."""

import hashlib

from app.core import jpeg
from app.core.errors import AppError, ValidationFailed
from app.modules.users.models import PHOTO_TAG_CHARS

PHOTO_MAX_BYTES = 256 * 1024
MAX_PIXELS_A_SIDE = 512


class PhotoTypeRefused(AppError):
    status_code = 415
    code = "users.photo_type"


def tag_of(data: bytes) -> str:
    """Names this very picture (part of its address, so a browser may keep it)."""
    return hashlib.sha256(data).hexdigest()[:PHOTO_TAG_CHARS]


def clean(data: bytes) -> bytes:
    """The picture alone; `PhotoTypeRefused` for anything that is no JPEG we keep, 422
    `users.photo_too_large` for more than 512 pixels a side."""
    try:
        return jpeg.clean(data, MAX_PIXELS_A_SIDE)
    except jpeg.NotAJpeg:
        raise PhotoTypeRefused() from None
    except jpeg.TooManyPixels:
        raise ValidationFailed(code="users.photo_too_large") from None
