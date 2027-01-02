"""Dodatne izmene prve faze (ulovi i komentari):
- prevelik id iz URL-a vraća JSON 404 umesto greške baze (500),
- naslov, tekst i vrsta od samih razmaka se odbijaju (strip pre validacije),
- datum ulova: tolerancija od jednog dana zbog vremenskih zona,
- greške validacije koriste zajednički format {"error", "details"}.
Bez prave baze: za zahteve koji bi stigli do baze servis je zamenjen."""
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from flask_jwt_extended import create_access_token

from backend.api.catches.schemas import CatchInSchema
from backend.api.comments.schemas import CommentInSchema
from backend.services import catch_service, comment_service
from backend.services.ids import MAX_DB_ID, is_db_id

from backend.infra.persistence.models.role_request_email import (
    RoleRequestEmail,
)

HUGE = 99_999_999_999
CATCH = {"species": "šaran", "weight_kg": 4.2, "length_cm": 60, "caught_on": "2026-11-01"}


@pytest.fixture(autouse=True)
def existing_user(monkeypatch):
    # Isto kao u test_upload_order.py: provera korisnika iz tokena ne ide u bazu.
    from backend.infra.security import auth

    user = SimpleNamespace(id=1)
    session = SimpleNamespace(get=lambda model, pk: user if pk == 1 else None)
    monkeypatch.setattr(auth, "db", SimpleNamespace(session=session))


@pytest.fixture
def auth(app):
    with app.app_context():
        return {"Authorization": f"Bearer {create_access_token(identity='1')}"}


# --- id van opsega ----------------------------------------------------------

def test_is_db_id_bounds():
    assert is_db_id(1) and is_db_id(MAX_DB_ID)
    assert not is_db_id(0) and not is_db_id(MAX_DB_ID + 1) and not is_db_id(HUGE)


@pytest.mark.parametrize(
    "method, url",
    [
        ("get", f"/api/catches/{HUGE}"),
        ("put", f"/api/catches/{HUGE}"),
        ("delete", f"/api/catches/{HUGE}"),
        ("get", f"/api/locations/{HUGE}/catches"),
        ("post", f"/api/locations/{HUGE}/catches"),
        ("get", f"/api/locations/{HUGE}/comments"),
        ("post", f"/api/locations/{HUGE}/comments"),
        ("delete", f"/api/comments/{HUGE}"),
    ],
)
def test_huge_id_returns_json_404(client, auth, method, url):
    body = CATCH if "catches" in url else {"title": "Naslov", "text": "Tekst"}
    res = getattr(client, method)(url, json=body, headers=auth)

    assert res.status_code == 404
    assert res.is_json and "error" in res.get_json()


# --- strip pre validacije ---------------------------------------------------

def test_comment_schema_rejects_whitespace_only():
    errors = CommentInSchema().validate({"title": "   ", "text": " \n\t "})
    assert set(errors) == {"title", "text"}


def test_comment_schema_strips_values():
    data = CommentInSchema().load({"title": "  Odlično mesto  ", "text": "  Šaran od 4 kg. "})
    assert data == {"title": "Odlično mesto", "text": "Šaran od 4 kg."}


def test_catch_schema_rejects_whitespace_species_and_strips():
    assert "species" in CatchInSchema().validate({**CATCH, "species": "    "})
    assert CatchInSchema().load({**CATCH, "species": "  som  "})["species"] == "som"


def test_whitespace_comment_is_400_and_sends_no_email(client, auth, monkeypatch):
    monkeypatch.setattr(comment_service, "ensure_location_exists", MagicMock())
    create = MagicMock()
    monkeypatch.setattr(comment_service, "create", create)

    res = client.post("/api/locations/1/comments", json={"title": "   ", "text": "   "}, headers=auth)

    assert res.status_code == 400
    create.assert_not_called()  # nema upisa, pa ni imejla autoru


def test_author_comment_on_own_location_queues_email(monkeypatch):
    location = {
        "location_name": "Srebrno jezero",
        "author_id": 7,
        "author_email": "author@example.com",
    }

    monkeypatch.setattr(
        comment_service,
        "_location_with_author",
        lambda _: location,
    )

    def set_author_name(comment):
        comment.author_name = "Autor Lokacije"
        return comment

    monkeypatch.setattr(
        comment_service,
        "_with_author_name",
        set_author_name,
    )

    add = MagicMock()
    commit = MagicMock()

    def assign_comment_id():
        comment = add.call_args_list[0].args[0]
        comment.id = 42

    flush = MagicMock(side_effect=assign_comment_id)

    monkeypatch.setattr(comment_service.db.session, "add", add)
    monkeypatch.setattr(comment_service.db.session, "flush", flush)
    monkeypatch.setattr(comment_service.db.session, "commit", commit)

    comment = comment_service.create(
        user_id=7,
        location_id=1,
        data={
            "title": "Moja lokacija",
            "text": "Dodao sam novi komentar.",
        },
    )

    assert comment.user_id == 7
    assert comment.id == 42

    assert add.call_count == 2
    assert add.call_args_list[0].args[0] is comment

    notification = add.call_args_list[1].args[0]

    assert isinstance(notification, RoleRequestEmail)
    assert notification.comment_id == 42
    assert notification.role_request_id is None
    assert notification.recipient == "author@example.com"
    assert "Srebrno jezero" in notification.subject
    assert "Autor Lokacije" in notification.body
    assert "Moja lokacija" in notification.body
    assert "Dodao sam novi komentar." in notification.body

    flush.assert_called_once()
    commit.assert_called_once()

# --- datum ulova ------------------------------------------------------------

def test_catch_date_allows_one_day_timezone_tolerance():
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    later = (date.today() + timedelta(days=2)).isoformat()
    assert "caught_on" not in CatchInSchema().validate({**CATCH, "caught_on": tomorrow})
    assert "caught_on" in CatchInSchema().validate({**CATCH, "caught_on": later})


# --- format grešaka ---------------------------------------------------------

@pytest.mark.parametrize(
    "url, body",
    [
        ("/api/locations/1/catches", {**CATCH, "weight_kg": -1}),
        ("/api/locations/1/comments", {"title": "", "text": ""}),
    ],
)
def test_validation_errors_use_details(client, auth, monkeypatch, url, body):
    monkeypatch.setattr(catch_service, "ensure_location_exists", MagicMock())
    monkeypatch.setattr(comment_service, "ensure_location_exists", MagicMock())

    res = client.post(url, json=body, headers=auth)

    assert res.status_code == 400
    payload = res.get_json()
    assert payload["error"] == "Neispravni podaci."
    assert "details" in payload and "fields" not in payload
