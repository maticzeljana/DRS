"""HTTP sloj blokade prijave: pravi servis i lažni Redis, bez baze."""
from datetime import date

import pytest

from backend.infra.persistence.models import User
from backend.infra.security.passwords import hash_password
from backend.services import auth_service

URL = "/api/auth/login"


@pytest.fixture(autouse=True)
def users_table(monkeypatch):
    u = User(
        first_name="Ana", last_name="Anić", email="ana@example.com",
        password_hash=hash_password("Lozinka123"), birth_date=date(2000, 1, 1), gender="female",
        country="Srbija", street="Ulica", street_number="1", role="angler",
    )
    u.id = 7
    monkeypatch.setattr(auth_service, "_find_user", lambda e: u if e == "ana@example.com" else None)


def attempt(client, password, email="ana@example.com"):
    return client.post(URL, json={"email": email, "password": password})


def test_three_wrong_passwords_give_401_401_429(client):
    assert attempt(client, "x").status_code == 401
    assert attempt(client, "x").status_code == 401
    res = attempt(client, "x")
    body = res.get_json()

    assert res.status_code == 429
    assert body["retry_after"] == 900
    assert "15 min" in body["error"]
    assert res.headers["Retry-After"] == "900"


def test_correct_password_is_429_during_the_block_and_gives_no_token(client):
    for _ in range(3):
        attempt(client, "x")
    res = attempt(client, "Lozinka123")
    assert res.status_code == 429
    assert "access_token" not in res.get_json()


def test_successful_login_in_between_resets_the_counter(client):
    attempt(client, "x")
    attempt(client, "x")
    assert attempt(client, "Lozinka123").status_code == 200
    assert attempt(client, "x").status_code == 401
    assert attempt(client, "x").status_code == 401


def test_other_emails_are_not_blocked(client):
    for _ in range(3):
        attempt(client, "x")
    assert attempt(client, "x", email="pera@example.com").status_code == 401


def test_email_case_does_not_bypass_the_block(client):
    for _ in range(3):
        attempt(client, "x")
    assert attempt(client, "Lozinka123", email="  ANA@Example.COM ").status_code == 429
