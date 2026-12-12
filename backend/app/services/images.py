import io

from PIL import Image, ImageOps, UnidentifiedImageError

Image.MAX_IMAGE_PIXELS = 40_000_000  # protection contre les « decompression bombs »
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MIN_SIDE = 100


class ImageError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def sanitize(raw: bytes, max_side: int = 1600) -> bytes:
    """Valide le vrai format, applique l'orientation, supprime EXIF/GPS (ré-encodage JPEG)."""
    try:
        probe = Image.open(io.BytesIO(raw))
        if probe.format not in ALLOWED_FORMATS:
            raise ImageError("unsupported_format")
        probe.verify()
        img = Image.open(io.BytesIO(raw))
        img = ImageOps.exif_transpose(img)
        if min(img.size) < MIN_SIDE:
            raise ImageError("image_too_small")
        img = img.convert("RGB")
        img.thumbnail((max_side, max_side))
        out = io.BytesIO()
        img.save(out, "JPEG", quality=88)  # sans paramètre exif : métadonnées supprimées
        return out.getvalue()
    except ImageError:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError, SyntaxError):
        raise ImageError("invalid_image") from None
