import io
from unittest.mock import patch

import pytest
from PIL import Image
from werkzeug.datastructures import FileStorage

from backend.infra.media import ImageUploadError, ImageValidationError, save_image
from backend.infra.media import storage


def make_file(fmt="PNG", name="a.png", size=(10, 10)):
    buf = io.BytesIO()
    Image.new("RGB", size, "blue").save(buf, fmt)
    buf.seek(0)
    return FileStorage(stream=buf, filename=name)


@pytest.fixture(autouse=True)
def cloud_env(monkeypatch):
    monkeypatch.setenv("CLOUDINARY_URL", "cloudinary://k:s@demo")


def test_returns_secure_url():
    with patch.object(storage.cloudinary.uploader, "upload", return_value={"secure_url": "https://x/y.png"}) as up:
        assert save_image(make_file(), "locations") == "https://x/y.png"
    assert up.call_args.kwargs["folder"] == "fishing/locations"


def test_rejects_non_image():
    f = FileStorage(stream=io.BytesIO(b"not an image"), filename="a.png")
    with pytest.raises(ImageValidationError):
        save_image(f, "catches")


def test_rejects_gif():
    with pytest.raises(ImageValidationError):
        save_image(make_file("GIF", "a.gif"), "catches")


def test_rejects_too_large(monkeypatch):
    monkeypatch.setattr(storage, "MAX_IMAGE_BYTES", 10)
    with pytest.raises(ImageValidationError):
        save_image(make_file(), "catches")


def test_rejects_missing_file():
    with pytest.raises(ImageValidationError):
        save_image(None, "catches")


def test_unknown_folder():
    with pytest.raises(ImageValidationError):
        save_image(make_file(), "nesto")


def test_missing_config(monkeypatch):
    monkeypatch.delenv("CLOUDINARY_URL")
    with pytest.raises(ImageUploadError):
        save_image(make_file(), "profiles")


def test_upload_failure_wrapped():
    with patch.object(storage.cloudinary.uploader, "upload", side_effect=RuntimeError("boom")):
        with pytest.raises(ImageUploadError):
            save_image(make_file(), "profiles")


def test_missing_secure_url_wrapped():
    with patch.object(storage.cloudinary.uploader, "upload", return_value={}):
        with pytest.raises(ImageUploadError):
            save_image(make_file(), "profiles")