import os
from urllib.parse import unquote, urlparse

import cloudinary
import cloudinary.uploader
from PIL import Image, UnidentifiedImageError
from werkzeug.datastructures import FileStorage

from .errors import ImageUploadError, ImageValidationError

MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
ALLOWED_FOLDERS = {"profiles", "locations", "catches", "comments", "misc"}


def _configure() -> None:
    """Proverava da je CLOUDINARY_URL podešen u .env fajlu."""
    url = os.getenv("CLOUDINARY_URL")
    if not url:
        raise ImageUploadError("Skladište slika nije podešeno (CLOUDINARY_URL).")

    try:
        parsed = urlparse(url)
        if parsed.scheme != "cloudinary" or not parsed.hostname or not parsed.username or not parsed.password:
            raise ValueError

        cloudinary.config(
            cloud_name=parsed.hostname,
            api_key=unquote(parsed.username),
            api_secret=unquote(parsed.password),
            secure=True,
        )
    except (TypeError, ValueError):
        raise ImageUploadError("CLOUDINARY_URL nije ispravno podešen.") from None


def _validate(file: FileStorage) -> None:
    if file is None or not file.filename:
        raise ImageValidationError("Slika nije priložena.")

    file.stream.seek(0, os.SEEK_END)
    size = file.stream.tell()
    file.stream.seek(0)
    if size == 0:
        raise ImageValidationError("Fajl je prazan.")
    if size > MAX_IMAGE_BYTES:
        raise ImageValidationError("Slika je veća od 5 MB.")

   
    try:
        with Image.open(file.stream) as img:
            img.verify()
            image_format = img.format
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ImageValidationError("Fajl nije ispravna slika.") from None
    finally:
        file.stream.seek(0)

    if image_format not in ALLOWED_FORMATS:
        raise ImageValidationError("Dozvoljeni formati slike: JPEG, PNG i WEBP.")


def save_image(file: FileStorage, folder: str = "misc") -> str:
    """Šalje sliku na Cloudinary i vraća njen URL. Folder je opcion."""
    if folder not in ALLOWED_FOLDERS:
        raise ImageValidationError(f"Nepoznat folder za slike: {folder}")

    _validate(file)
    _configure()

    try:
        result = cloudinary.uploader.upload(
            file.stream,
            folder=f"fishing/{folder}",
            resource_type="image",
            timeout=15,
        )
    except Exception as exc:  
        raise ImageUploadError("Slanje slike nije uspelo.") from exc

    secure_url = result.get("secure_url") if isinstance(result, dict) else None
    if not secure_url:
        raise ImageUploadError("Cloudinary nije vratio URL slike.")

    return secure_url