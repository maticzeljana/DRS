"""Redosled u rutama sa slikom: sve provere (podaci, lokacija, vlasništvo) idu PRE
slanja slike, da neuspeo zahtev ne ostavi sliku u skladištu bez zapisa u bazi.
Servisi i save_image su zamenjeni, pa test ne dira bazu ni Cloudinary."""
import io
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from flask_jwt_extended import create_access_token

from backend.api.catches import routes as catch_routes
from backend.api.comments import routes as comment_routes
from backend.services import catch_service, comment_service
from backend.services.catch_service import LocationNotFound as CatchLocationNotFound
from backend.services.catch_service import NotCatchOwner
from backend.services.comment_service import LocationNotFound as CommentLocationNotFound

CATCH_FORM = {"species": "šaran", "weight_kg": "4.2", "length_cm": "60", "caught_on": "2026-11-01"}
COMMENT_FORM = {"title": "Odlično mesto", "text": "Šaran od 4 kg."}


def _image():
    return (io.BytesIO(b"fake-image-bytes"), "riba.png")


def fake_catch(**override):
    data = dict(
        id=1, user_id=1, location_id=1, species="šaran", weight_kg=4.2, length_cm=60.0,
        caught_on=None, image_url=None, created_at=None,
    )
    data.update(override)
    return SimpleNamespace(**data)


def fake_comment(**override):
    data = dict(
        id=1, user_id=1, author_name="Ana Anić", location_id=1, title="Odlično mesto",
        text="Šaran od 4 kg.", image_url=None, created_at=None,
    )
    data.update(override)
    return SimpleNamespace(**data)

@pytest.fixture(autouse=True)
def existing_user(monkeypatch):
    from backend.infra.security import auth

    user = SimpleNamespace(id=1)

    session = SimpleNamespace(
        get=lambda model, pk: user if pk == 1 else None
    )

    monkeypatch.setattr(
        auth,
        "db",
        SimpleNamespace(session=session),
    )

@pytest.fixture
def auth(app):
    with app.app_context():
        return {"Authorization": f"Bearer {create_access_token(identity='1')}"}


@pytest.fixture
def catch_upload(monkeypatch):
    upload = MagicMock(return_value="https://cdn.example/catches/x.jpg")
    monkeypatch.setattr(catch_routes, "save_image", upload)
    return upload


@pytest.fixture
def comment_upload(monkeypatch):
    upload = MagicMock(return_value="https://cdn.example/comments/x.jpg")
    monkeypatch.setattr(comment_routes, "save_image", upload)
    return upload


# --- ulovi -------------------------------------------------------------------

def test_catch_missing_location_does_not_upload(client, auth, catch_upload, monkeypatch):
    monkeypatch.setattr(catch_service, "ensure_location_exists", MagicMock(side_effect=CatchLocationNotFound()))
    create = MagicMock()
    monkeypatch.setattr(catch_service, "create", create)

    res = client.post("/api/locations/999/catches", data={**CATCH_FORM, "image": _image()},
                      headers=auth, content_type="multipart/form-data")

    assert res.status_code == 404
    catch_upload.assert_not_called()
    create.assert_not_called()


def test_catch_invalid_data_does_not_upload(client, auth, catch_upload, monkeypatch):
    ensure = MagicMock()
    monkeypatch.setattr(catch_service, "ensure_location_exists", ensure)

    res = client.post("/api/locations/1/catches", data={**CATCH_FORM, "weight_kg": "-1", "image": _image()},
                      headers=auth, content_type="multipart/form-data")

    assert res.status_code == 400
    catch_upload.assert_not_called()
    ensure.assert_not_called()


def test_catch_valid_request_uploads_once_and_saves_url(client, auth, catch_upload, monkeypatch):
    monkeypatch.setattr(catch_service, "ensure_location_exists", MagicMock())
    create = MagicMock(return_value=fake_catch(image_url="https://cdn.example/catches/x.jpg"))
    monkeypatch.setattr(catch_service, "create", create)

    res = client.post("/api/locations/1/catches", data={**CATCH_FORM, "image": _image()},
                      headers=auth, content_type="multipart/form-data")

    assert res.status_code == 201
    catch_upload.assert_called_once()
    assert create.call_args.args[3] == "https://cdn.example/catches/x.jpg"


def test_update_foreign_catch_does_not_upload(client, auth, catch_upload, monkeypatch):
    monkeypatch.setattr(catch_service, "get_own", MagicMock(side_effect=NotCatchOwner()))

    res = client.put("/api/catches/7", data={**CATCH_FORM, "image": _image()},
                     headers=auth, content_type="multipart/form-data")

    assert res.status_code == 403
    catch_upload.assert_not_called()


# --- komentari ---------------------------------------------------------------

def test_comment_missing_location_does_not_upload(client, auth, comment_upload, monkeypatch):
    monkeypatch.setattr(comment_service, "ensure_location_exists", MagicMock(side_effect=CommentLocationNotFound()))
    create = MagicMock()
    monkeypatch.setattr(comment_service, "create", create)

    res = client.post("/api/locations/999/comments", data={**COMMENT_FORM, "image": _image()},
                      headers=auth, content_type="multipart/form-data")

    assert res.status_code == 404
    comment_upload.assert_not_called()
    create.assert_not_called()


def test_comment_invalid_data_does_not_upload(client, auth, comment_upload, monkeypatch):
    ensure = MagicMock()
    monkeypatch.setattr(comment_service, "ensure_location_exists", ensure)

    res = client.post("/api/locations/1/comments", data={"title": "", "text": "", "image": _image()},
                      headers=auth, content_type="multipart/form-data")

    assert res.status_code == 400
    comment_upload.assert_not_called()
    ensure.assert_not_called()


def test_comment_valid_request_uploads_once(client, auth, comment_upload, monkeypatch):
    monkeypatch.setattr(comment_service, "ensure_location_exists", MagicMock())
    create = MagicMock(return_value=fake_comment(image_url="https://cdn.example/comments/x.jpg"))
    monkeypatch.setattr(comment_service, "create", create)

    res = client.post("/api/locations/1/comments", data={**COMMENT_FORM, "image": _image()},
                      headers=auth, content_type="multipart/form-data")

    assert res.status_code == 201
    comment_upload.assert_called_once()
    assert create.call_args.args[3] == "https://cdn.example/comments/x.jpg"
