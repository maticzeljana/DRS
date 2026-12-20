"""PUT /api/users/me/password: HTTP sloj sa lažnom bazom i lažnim Redis-om."""
import time
from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from flask_jwt_extended import create_access_token

from backend.infra.persistence.models import User
from backend.infra.redis import RedisError, token_blocklist
from backend.infra.security import auth as auth_module
from backend.infra.security.passwords import hash_password, verify_password
from backend.services import auth_service, user_service

URL = "/api/users/me/password"
OLD, NEW = "Staralozinka1", "Novalozinka2"


@pytest.fixture
def table(monkeypatch):
    u = User(
        first_name="Ana", last_name="Anić", email="ana@example.com", password_hash=hash_password(OLD),
        birth_date=date(2000, 1, 1), gender="female", country="Srbija", street="Ulica",
        street_number="1", role="angler",
    )
    u.id = 7
    u.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows = {7: u}
    monkeypatch.setattr(auth_module, "db", SimpleNamespace(session=SimpleNamespace(get=lambda m, pk: rows.get(pk))))
    monkeypatch.setattr(user_service, "db", MagicMock())
    monkeypatch.setattr(auth_service, "_find_user", lambda email: u if email == "ana@example.com" else None)
    return rows


def token(app):
    with app.app_context():
        return create_access_token(identity="7")


def bearer(tok):
    return {"Authorization": f"Bearer {tok}"}


def put(client, tok, current=OLD, new=NEW, **extra):
    return client.put(URL, json={"current_password": current, "new_password": new, **extra}, headers=bearer(tok))


def test_success_returns_a_new_working_token(client, app, table):
    old = token(app)
    res = put(client, old)
    body = res.get_json()

    assert res.status_code == 200
    assert body["message"] == "Lozinka je promenjena."
    assert body["token_type"] == "Bearer" and body["access_token"] != old
    assert client.get("/api/users/me", headers=bearer(body["access_token"])).status_code == 200


def test_the_password_really_changes(client, app, table):
    put(client, token(app))
    assert verify_password(table[7].password_hash, NEW)
    assert not verify_password(table[7].password_hash, OLD)


def test_old_token_stops_working_everywhere(client, app, table):
    old = token(app)
    put(client, old)

    for url in ("/api/users/me", "/api/locations"):  # login_required i obični @jwt_required()
        res = client.get(url, headers=bearer(old))
        assert res.status_code == 401
        assert "Sesija je završena" in res.get_json()["error"]


def test_login_works_with_the_new_password_only(client, app, table):
    put(client, token(app))
    assert client.post("/api/auth/login", json={"email": "ana@example.com", "password": OLD}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "ana@example.com", "password": NEW}).status_code == 200


def test_wrong_current_password_is_400_with_details_and_never_401(client, app, table):
    res = put(client, token(app), current="pogresna1")
    body = res.get_json()

    assert res.status_code == 400
    assert body["details"] == {"current_password": ["Trenutna lozinka nije ispravna."]}
    assert verify_password(table[7].password_hash, OLD)


def test_wrong_current_password_leaves_the_session_alive(client, app, table):
    tok = token(app)
    put(client, tok, current="pogresna1")
    assert client.get("/api/users/me", headers=bearer(tok)).status_code == 200


def test_three_wrong_attempts_give_429_with_retry_after(client, app, table):
    tok = token(app)
    assert put(client, tok, current="x1").status_code == 400
    assert put(client, tok, current="x2").status_code == 400
    res = put(client, tok, current="x3")

    assert res.status_code == 429
    assert res.get_json()["retry_after"] == 900
    assert res.headers["Retry-After"] == "900"


def test_correct_password_is_rejected_during_the_block(client, app, table):
    tok = token(app)
    for i in range(3):
        put(client, tok, current=f"pogresna{i}")
    assert put(client, tok).status_code == 429
    assert verify_password(table[7].password_hash, OLD)


def test_wrong_attempts_here_also_block_the_login_form(client, app, table):
    tok = token(app)
    for i in range(3):
        put(client, tok, current=f"pogresna{i}")
    res = client.post("/api/auth/login", json={"email": "ana@example.com", "password": OLD})
    assert res.status_code == 429


def test_same_password_is_rejected(client, app, table):
    res = put(client, token(app), new=OLD)
    assert res.status_code == 400
    assert "new_password" in res.get_json()["details"]


@pytest.mark.parametrize("new", ["Ab1", "samoslova", "12345678"])
def test_weak_new_password_is_400(client, app, table, new):
    res = put(client, token(app), new=new)
    assert res.status_code == 400
    assert "new_password" in res.get_json()["details"]
    assert verify_password(table[7].password_hash, OLD)


def test_missing_fields_and_unknown_fields_are_400(client, app, table):
    tok = token(app)
    assert client.put(URL, json={"new_password": NEW}, headers=bearer(tok)).status_code == 400
    assert put(client, tok, email="drugi@example.com").status_code == 400
    assert client.put(URL, json=[1], headers=bearer(tok)).status_code == 400


def test_requires_login(client, table):
    res = client.put(URL, json={"current_password": OLD, "new_password": NEW})
    assert res.status_code == 401
    assert "error" in res.get_json()


def test_an_already_logged_out_token_cannot_change_the_password(client, app, table):
    tok = token(app)
    client.post("/api/auth/logout", headers=bearer(tok))
    assert put(client, tok).status_code == 401
    assert verify_password(table[7].password_hash, OLD)


def test_change_still_succeeds_if_redis_is_down_for_the_blocklist(client, app, table, monkeypatch):
    def boom(jti, exp):
        raise RedisError("Redis ne radi")

    monkeypatch.setattr(token_blocklist, "revoke", boom)
    res = put(client, token(app))
    assert res.status_code == 200
    assert verify_password(table[7].password_hash, NEW)


def test_other_sessions_of_the_same_user_stay_valid_until_they_expire(client, app, table):
    with app.app_context():
        other = create_access_token(identity="7")  # druga sesija istog korisnika (ne može se poništiti bez evidencije tokena)
    put(client, token(app))
    assert client.get("/api/users/me", headers=bearer(other)).status_code == 200
