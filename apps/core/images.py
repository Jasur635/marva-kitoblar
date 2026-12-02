"""Yuklangan rasmlarni tekshirish va kichraytirish."""
import logging

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.utils.translation import gettext_lazy as _
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)

ALLOWED_IMAGE_EXTENSIONS = ["jpg", "jpeg", "png", "webp"]
image_extension_validator = FileExtensionValidator(ALLOWED_IMAGE_EXTENSIONS)


def validate_image_size(file):
    limit_mb = getattr(settings, "MAX_IMAGE_UPLOAD_MB", 5)
    if file and file.size > limit_mb * 1024 * 1024:
        raise ValidationError(
            _("Image is too large. Maximum size is %(mb)s MB."), params={"mb": limit_mb}
        )


def validate_panorama_size(file):
    limit_mb = getattr(settings, "MAX_PANORAMA_UPLOAD_MB", 40)
    if file and file.size > limit_mb * 1024 * 1024:
        raise ValidationError(
            _("Image is too large. Maximum size is %(mb)s MB."), params={"mb": limit_mb}
        )


def shrink_image(field, max_side: int = 1600) -> None:
    """Rasm katta bo'lsa, uni `max_side` pikselgacha kichraytiradi (joyida)."""
    if not field:
        return
    try:
        path = field.path
    except (ValueError, NotImplementedError):
        return
    try:
        with Image.open(path) as original:
            image = ImageOps.exif_transpose(original)
            if max(image.size) <= max_side:
                return
            image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
            fmt = (original.format or "").upper()
        if fmt in {"JPEG", "JPG"} and image.mode not in ("RGB", "L"):
            image = image.convert("RGB")
        save_kwargs = {"optimize": True}
        if fmt in {"JPEG", "JPG", "WEBP"}:
            save_kwargs["quality"] = 85
        image.save(path, format=fmt or None, **save_kwargs)
    except (OSError, ValueError) as exc:  # buzilgan fayl va h.k.
        logger.warning("Rasmni kichraytirib bo'lmadi (%s): %s", path, exc)
