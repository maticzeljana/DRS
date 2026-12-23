"""Rute /api/locations sa zamenjenim servisom: proverava HTTP sloj
(JWT, parsiranje, validaciju, kodove i format grešaka), bez baze."""
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from flask_jwt_extended import create_access_token

from backend.domain import NotFoundError, PermissionDeniedError
from backend.services import location_service, rating_service

URL = "/api/locations"

BODY = {
    "name": "Test lokacija",
    "latitude": 45.0,
    "longitude": 20.0,
    "water_type": "reka",
    "target_fish": ["som"],
    "season": "leto",
    "time_of_day": "zora",
    "duration": "3 sata",
    "difficulty": "beginner",
    "anglers_count": 2,
    "equipment": "Štap",
    "technique": "Plovak",
    "tags": ["besplatno"],
}


def fake_location(**override):
    data = dict(
        id=5, author_id=1, author=SimpleNamespace(first_name="Ana", last_name="Anić"),
        image_url=None, **BODY,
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

@pytest.fixture(autouse=True)
def no_stats(monkeypatch):
    """attach_stats pita bazu, a ovde se proverava samo HTTP sloj."""
    monkeypatch.setattr(location_service, "attach_stats", lambda locations, user_id: locations)


@pytest.fixture
def auth(app):
    with app.app_context():
        return {"Authorization": f"Bearer {create_access_token(identity='1')}"}


def test_requires_token(client):
    assert client.get(URL).status_code == 401
    assert client.post(URL, json=BODY).status_code == 401


def test_list_returns_locations_with_author_name(client, auth, monkeypatch):
    monkeypatch.setattr(location_service, "list_all", lambda: [fake_location()])
    res = client.get(URL, headers=auth)
    assert res.status_code == 200
    assert res.get_json()[0]["author_name"] == "Ana Anić"


def test_get_missing_is_404(client, auth, monkeypatch):
    monkeypatch.setattr(location_service, "get", MagicMock(side_effect=NotFoundError("Lokacija ne postoji.")))
    res = client.get(f"{URL}/99", headers=auth)
    assert res.status_code == 404
    assert res.get_json() == {"error": "Lokacija ne postoji."}


def test_get_overflow_id_is_404(client, auth, monkeypatch):
    get = MagicMock(side_effect=NotFoundError("Lokacija nije pronađena."))
    monkeypatch.setattr(location_service, "get", get)
    res = client.get(f"{URL}/99999999999", headers=auth)
    assert res.status_code == 404
    assert res.get_json() == {"error": "Lokacija nije pronađena."}


def test_create_returns_201_and_passes_user_id(client, auth, monkeypatch):
    create = MagicMock(return_value=fake_location())
    monkeypatch.setattr(location_service, "create", create)
    res = client.post(URL, json=BODY, headers=auth)
    assert res.status_code == 201
    assert create.call_args.args[0] == 1
    assert create.call_args.args[1]["name"] == "Test lokacija"


def test_create_invalid_coordinates_is_400_and_service_not_called(client, auth, monkeypatch):
    create = MagicMock()
    monkeypatch.setattr(location_service, "create", create)
    res = client.post(URL, json={**BODY, "latitude": 95}, headers=auth)
    assert res.status_code == 400
    assert res.get_json()["error"] == "Neispravni podaci."
    assert "latitude" in res.get_json()["details"]
    create.assert_not_called()


def test_create_non_json_body_is_400(client, auth):
    assert client.post(URL, data="nije json", headers=auth).status_code in (400, 415)


def test_create_json_null_body_is_400(client, auth, monkeypatch):
    create = MagicMock()
    monkeypatch.setattr(location_service, "create", create)
    res = client.post(
        URL, data="null", content_type="application/json", headers=auth
    )
    assert res.status_code == 400
    create.assert_not_called()


def test_create_forbidden_for_non_author(client, auth, monkeypatch):
    monkeypatch.setattr(
        location_service, "create", MagicMock(side_effect=PermissionDeniedError("Samo autori."))
    )
    res = client.post(URL, json=BODY, headers=auth)
    assert res.status_code == 403
    assert res.get_json() == {"error": "Samo autori."}


def test_update_forbidden_for_other_user(client, auth, monkeypatch):
    monkeypatch.setattr(
        location_service, "update", MagicMock(side_effect=PermissionDeniedError("Nisi autor."))
    )
    assert client.put(f"{URL}/5", json=BODY, headers=auth).status_code == 403


def test_update_requires_all_fields(client, auth, monkeypatch):
    update = MagicMock()
    monkeypatch.setattr(location_service, "update", update)
    res = client.put(f"{URL}/5", json={"name": "Samo ime"}, headers=auth)
    assert res.status_code == 400
    update.assert_not_called()


def test_delete_returns_204(client, auth, monkeypatch):
    delete = MagicMock()
    monkeypatch.setattr(location_service, "delete", delete)
    res = client.delete(f"{URL}/5", headers=auth)
    assert res.status_code == 204
    delete.assert_called_once_with(5, 1)


def test_delete_missing_is_404(client, auth, monkeypatch):
    monkeypatch.setattr(location_service, "delete", MagicMock(side_effect=NotFoundError("Lokacija ne postoji.")))
    assert client.delete(f"{URL}/99", headers=auth).status_code == 404

# --- ocene i omiljene ---------------------------------------------------------

def test_rate_returns_location_and_passes_value(client, auth, monkeypatch):
    set_rating = MagicMock()
    monkeypatch.setattr(rating_service, "set_rating", set_rating)
    monkeypatch.setattr(location_service, "get", lambda location_id: fake_location())
    res = client.put(f"{URL}/5/rating", json={"value": 4}, headers=auth)
    assert res.status_code == 200
    set_rating.assert_called_once_with(5, 1, 4)


@pytest.mark.parametrize("value", [0, 6, 3.5, "4", None, True])
def test_rate_rejects_bad_value(client, auth, monkeypatch, value):
    set_rating = MagicMock()
    monkeypatch.setattr(rating_service, "set_rating", set_rating)
    res = client.put(f"{URL}/5/rating", json={"value": value}, headers=auth)
    assert res.status_code == 400
    set_rating.assert_not_called()


def test_author_cannot_rate_own_location(client, auth, monkeypatch):
    monkeypatch.setattr(
        rating_service, "set_rating",
        MagicMock(side_effect=PermissionDeniedError("Autor ne može da oceni svoju lokaciju.")),
    )
    res = client.put(f"{URL}/5/rating", json={"value": 5}, headers=auth)
    assert res.status_code == 403
    assert res.get_json() == {"error": "Autor ne može da oceni svoju lokaciju."}


def test_rate_missing_location_is_404(client, auth, monkeypatch):
    monkeypatch.setattr(
        rating_service, "set_rating", MagicMock(side_effect=NotFoundError("Lokacija ne postoji."))
    )
    assert client.put(f"{URL}/99/rating", json={"value": 5}, headers=auth).status_code == 404


def test_remove_rating(client, auth, monkeypatch):
    remove = MagicMock()
    monkeypatch.setattr(rating_service, "remove_rating", remove)
    monkeypatch.setattr(location_service, "get", lambda location_id: fake_location())
    assert client.delete(f"{URL}/5/rating", headers=auth).status_code == 200
    remove.assert_called_once_with(5, 1)


def test_add_and_remove_favorite(client, auth, monkeypatch):
    add, remove = MagicMock(), MagicMock()
    monkeypatch.setattr(rating_service, "add_favorite", add)
    monkeypatch.setattr(rating_service, "remove_favorite", remove)
    monkeypatch.setattr(location_service, "get", lambda location_id: fake_location())
    assert client.put(f"{URL}/5/favorite", headers=auth).status_code == 200
    assert client.delete(f"{URL}/5/favorite", headers=auth).status_code == 200
    add.assert_called_once_with(5, 1)
    remove.assert_called_once_with(5, 1)


def test_rating_and_favorite_require_token(client):
    assert client.put(f"{URL}/5/rating", json={"value": 5}).status_code == 401
    assert client.put(f"{URL}/5/favorite").status_code == 401


def test_favorites_list_requires_token(client):
    assert client.get("/api/favorites").status_code == 401


def test_favorites_list_returns_locations(client, auth, monkeypatch):
    monkeypatch.setattr(
        location_service,
        "list_favorites",
        MagicMock(return_value=[fake_location()]),
    )
    res = client.get("/api/favorites", headers=auth)
    assert res.status_code == 200
    assert res.get_json()[0]["id"] == 5