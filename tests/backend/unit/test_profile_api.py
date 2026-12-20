"""PUT/DELETE /api/users/me*: HTTP sloj sa lažnom bazom (bez Cloudinary-ja i PostgreSQL-a)."""
import io
from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from flask_jwt_extended import create_access_token
from PIL import Image

from backend.infra.persistence.models import User
from backend.infra.security import auth as auth_module
from backend.services import user_service

ME = "/api/users/me"
IMAGE = "/api/users/me/image"


@pytest.fixture
def table(monkeypatch):
    u = User(
        first_name="Ana", last_name="Anić", email="ana@example.com", password_hash="tajni-hes",
        birth_date=date(2000, 1, 1), gender="female", country="Srbija", street="Ulica",
        street_number="1", role="author",
    )
    u.id = 7
    u.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows = {7: u}
    fake_db = SimpleNamespace(session=SimpleNamespace(get=lambda model, pk: rows.get(pk)))
    monkeypatch.setattr(auth_module, "db", fake_db)  # login_required čita korisnika
    monkeypatch.setattr(user_service, "db", MagicMock())  # servis ne piše u pravu bazu
    monkeypatch.setattr(user_service, "_email_taken_by_other", lambda email, uid: email == "zauzet@example.com")
    return rows


def auth(app):
    with app.app_context():
        return {"Authorization": f"Bearer {create_access_token(identity='7')}"}


def body(**override):
    b = {
        "first_name": "Marija", "last_name": "Marić", "email": "Marija@Example.com",
        "birth_date": "1995-05-05", "gender": "other", "country": "Hrvatska",
        "street": "Nova", "street_number": "22b",
    }
    b.update(override)
    return b


def png_bytes() -> io.BytesIO:
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), "red").save(buf, "PNG")
    buf.seek(0)
    return buf


# ---- PUT /me ---------------------------------------------------------------------------

def test_update_returns_the_updated_public_user(client, app, table):
    res = client.put(ME, json=body(), headers=auth(app))
    data = res.get_json()

    assert res.status_code == 200
    assert (data["first_name"], data["email"], data["country"]) == ("Marija", "marija@example.com", "Hrvatska")
    assert data["birth_date"] == "1995-05-05" and data["gender"] == "other"
    assert data["id"] == 7 and data["role"] == "author"
    assert "password_hash" not in data
    assert table[7].first_name == "Marija"


def test_update_is_visible_on_the_next_get(client, app, table):
    client.put(ME, json=body(), headers=auth(app))
    assert client.get(ME, headers=auth(app)).get_json()["last_name"] == "Marić"


def test_role_cannot_be_changed_through_the_profile(client, app, table):
    res = client.put(ME, json=body(role="admin"), headers=auth(app))
    assert res.status_code == 400
    assert "role" in res.get_json()["details"]
    assert table[7].role == "author"


def test_image_url_cannot_be_set_through_the_json_profile(client, app, table):
    assert client.put(ME, json=body(image_url="http://x/y.png"), headers=auth(app)).status_code == 400


def test_validation_errors_are_400_with_details(client, app, table):
    res = client.put(ME, json=body(email="nije-imejl", gender="xyz"), headers=auth(app))
    assert res.status_code == 400
    assert {"email", "gender"} <= set(res.get_json()["details"])
    assert table[7].first_name == "Ana"


def test_missing_fields_are_400(client, app, table):
    assert client.put(ME, json={"first_name": "Marija"}, headers=auth(app)).status_code == 400


def test_email_of_another_user_is_409(client, app, table):
    res = client.put(ME, json=body(email="zauzet@example.com"), headers=auth(app))
    assert res.status_code == 409
    assert "error" in res.get_json()


def test_bad_json_body_is_400(client, app, table):
    assert client.put(ME, data="nije json", content_type="application/json", headers=auth(app)).status_code == 400
    assert client.put(ME, json=[1], headers=auth(app)).status_code == 400


@pytest.mark.parametrize("method,url", [("put", ME), ("put", IMAGE), ("delete", IMAGE)])
def test_every_profile_route_requires_login(client, table, method, url):
    res = getattr(client, method)(url)
    assert res.status_code == 401
    assert "error" in res.get_json()


# ---- slika -----------------------------------------------------------------------------

def test_upload_image_sets_image_url(client, app, table, monkeypatch):
    upload = MagicMock(return_value="https://cdn/profil.png")
    monkeypatch.setattr(user_service, "save_image", upload)

    res = client.put(IMAGE, data={"image": (png_bytes(), "ja.png")}, headers=auth(app),
                     content_type="multipart/form-data")

    assert res.status_code == 200
    assert res.get_json()["image_url"] == "https://cdn/profil.png"
    assert upload.call_args.args[1] == "profiles"


def test_upload_without_a_file_is_400(client, app, table):
    res = client.put(IMAGE, data={}, headers=auth(app), content_type="multipart/form-data")
    assert res.status_code == 400
    assert "Slika nije priložena" in res.get_json()["error"]


def test_upload_of_a_non_image_is_rejected_by_real_validation(client, app, table):
    res = client.put(IMAGE, data={"image": (io.BytesIO(b"ovo nije slika"), "fake.png")},
                     headers=auth(app), content_type="multipart/form-data")
    assert res.status_code == 400
    assert "ispravna slika" in res.get_json()["error"]
    assert table[7].image_url is None


def test_upload_failure_is_502_and_keeps_old_image(client, app, table, monkeypatch):
    from backend.infra.media import ImageUploadError

    table[7].image_url = "https://stara/a.png"
    monkeypatch.setattr(user_service, "save_image", MagicMock(side_effect=ImageUploadError("Slanje slike nije uspelo.")))

    res = client.put(IMAGE, data={"image": (png_bytes(), "ja.png")}, headers=auth(app),
                     content_type="multipart/form-data")

    assert res.status_code == 502
    assert table[7].image_url == "https://stara/a.png"


def test_remove_image(client, app, table):
    table[7].image_url = "https://stara/a.png"
    res = client.delete(IMAGE, headers=auth(app))
    assert res.status_code == 200
    assert res.get_json()["image_url"] is None
