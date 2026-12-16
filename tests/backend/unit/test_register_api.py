"""Ruta /api/auth/register sa zamenjenim servisom: proverava HTTP sloj
(parsiranje, validaciju, kodove i format grešaka), bez baze."""
from datetime import date, datetime, timezone
from unittest.mock import MagicMock

import pytest

from backend.domain import ConflictError, UserRole
from backend.infra.persistence.models import User
from backend.services import auth_service

URL = "/api/auth/register"


def payload(**override):
    body = {
        "first_name": "Ana",
        "last_name": "Anić",
        "email": "Ana@Example.com",
        "password": "Lozinka123",
        "birth_date": "2000-01-01",
        "gender": "female",
        "country": "Srbija",
        "street": "Ulica",
        "street_number": "1",
    }
    body.update(override)
    return body


@pytest.fixture
def service(monkeypatch):
    def fake_register(data):
        user = User(
            first_name=data["first_name"], last_name=data["last_name"], email=data["email"],
            password_hash="tajni-hes", birth_date=data["birth_date"], gender=data["gender"],
            country=data["country"], street=data["street"], street_number=data["street_number"],
            role=UserRole.ANGLER,
        )
        user.id = 7
        user.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
        return user

    mock = MagicMock(side_effect=fake_register)
    monkeypatch.setattr(auth_service, "register_user", mock)
    return mock


def test_success_returns_201_and_public_user(client, service):
    response = client.post(URL, json=payload())
    body = response.get_json()

    assert response.status_code == 201
    assert body["id"] == 7
    assert body["role"] == "angler"
    assert body["birth_date"] == "2000-01-01"
    assert "password" not in body and "password_hash" not in body


def test_service_receives_normalized_validated_data(client, service):
    client.post(URL, json=payload())
    sent = service.call_args.args[0]
    assert sent["email"] == "ana@example.com"
    assert sent["birth_date"] == date(2000, 1, 1)


def test_conflict_maps_to_409_with_error_key(client, monkeypatch):
    monkeypatch.setattr(
        auth_service, "register_user", MagicMock(side_effect=ConflictError("Već postoji."))
    )
    response = client.post(URL, json=payload())
    assert response.status_code == 409
    assert response.get_json() == {"error": "Već postoji."}


def test_validation_error_is_400_with_details_and_service_not_called(client, service):
    response = client.post(URL, json=payload(email="nije-imejl", password="a"))
    body = response.get_json()

    assert response.status_code == 400
    assert body["error"] == "Neispravni podaci."
    assert {"email", "password"} <= set(body["details"])
    service.assert_not_called()


def test_role_in_body_is_rejected_and_service_not_called(client, service):
    response = client.post(URL, json=payload(role="admin"))
    assert response.status_code == 400
    assert "role" in response.get_json()["details"]
    service.assert_not_called()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"data": "ovo nije json", "content_type": "application/json"},
        {"json": [1, 2, 3]},
        {"json": "tekst"},
        {"data": "a=b"},
        {},
    ],
)
def test_bad_bodies_are_400(client, service, kwargs):
    response = client.post(URL, **kwargs)
    assert response.status_code == 400
    assert "error" in response.get_json()
    service.assert_not_called()


def test_wrong_method_is_405_json(client):
    response = client.get(URL)
    assert response.status_code == 405
    assert "error" in response.get_json()


def test_unknown_route_is_404_json(client):
    response = client.get("/api/nepostojeca")
    assert response.status_code == 404
    assert "error" in response.get_json()


def test_health(client):
    assert client.get("/api/health").get_json() == {"status": "ok"}
