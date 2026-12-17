from datetime import date, datetime, timezone
from unittest.mock import MagicMock

import pytest

from backend.domain import AuthenticationError
from backend.infra.persistence.models import User
from backend.services import auth_service

URL = "/api/auth/login"


def make_user():
    u = User(
        first_name="Ana", last_name="Anić", email="ana@example.com", password_hash="tajni-hes",
        birth_date=date(2000, 1, 1), gender="female", country="Srbija", street="Ulica",
        street_number="1", role="author",
    )
    u.id = 7
    u.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return u


@pytest.fixture
def service(monkeypatch):
    mock = MagicMock(return_value=(make_user(), "jwt-token"))
    monkeypatch.setattr(auth_service, "login_user", mock)
    return mock


def test_success_returns_token_and_public_user(client, service):
    res = client.post(URL, json={"email": "ana@example.com", "password": "Lozinka123"})
    body = res.get_json()

    assert res.status_code == 200
    assert body["access_token"] == "jwt-token"
    assert body["token_type"] == "Bearer"
    assert body["user"]["id"] == 7
    assert body["user"]["role"] == "author"
    assert "password" not in body["user"] and "password_hash" not in body["user"]


def test_service_receives_normalized_email(client, service):
    client.post(URL, json={"email": "  Ana@Example.COM ", "password": "Lozinka123"})
    service.assert_called_once_with("ana@example.com", "Lozinka123")


def test_wrong_credentials_are_401_with_error_key(client, monkeypatch):
    monkeypatch.setattr(
        auth_service, "login_user", MagicMock(side_effect=AuthenticationError("Pogrešan imejl ili lozinka."))
    )
    res = client.post(URL, json={"email": "ana@example.com", "password": "x"})
    assert res.status_code == 401
    assert res.get_json() == {"error": "Pogrešan imejl ili lozinka."}


def test_validation_errors_are_400_and_service_not_called(client, service):
    res = client.post(URL, json={"email": "nije-imejl"})
    body = res.get_json()
    assert res.status_code == 400
    assert {"email", "password"} <= set(body["details"])
    service.assert_not_called()


def test_unknown_fields_are_rejected(client, service):
    res = client.post(URL, json={"email": "a@b.com", "password": "x", "role": "admin"})
    assert res.status_code == 400
    service.assert_not_called()


@pytest.mark.parametrize(
    "kwargs",
    [{"data": "nije json", "content_type": "application/json"}, {"json": [1]}, {"data": "a=b"}, {}],
)
def test_bad_bodies_are_400(client, service, kwargs):
    res = client.post(URL, **kwargs)
    assert res.status_code == 400
    assert "error" in res.get_json()
    service.assert_not_called()


def test_get_is_405_json(client):
    res = client.get(URL)
    assert res.status_code == 405
    assert "error" in res.get_json()
