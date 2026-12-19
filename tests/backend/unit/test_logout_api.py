"""POST /api/auth/logout i odbijanje odjavljenih tokena na rutama sa @jwt_required()."""
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest
from flask_jwt_extended import create_access_token, decode_token

from backend.infra.persistence.models import User
from backend.infra.redis import RedisError, token_blocklist
from backend.infra.security import auth as auth_module

LOGOUT = "/api/auth/logout"
ME = "/api/users/me"
LOCATIONS = "/api/locations"  # ruta ostalih članica, zaštićena sa @jwt_required()


@pytest.fixture(autouse=True)
def users_table(monkeypatch):
    u = User(
        first_name="Ana", last_name="Anić", email="ana@example.com", password_hash="x",
        birth_date=date(2000, 1, 1), gender="female", country="Srbija", street="Ulica",
        street_number="1", role="angler",
    )
    u.id = 7
    u.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    fake_db = SimpleNamespace(session=SimpleNamespace(get=lambda model, pk: u if pk == 7 else None))
    monkeypatch.setattr(auth_module, "db", fake_db)


def new_token(app):
    with app.app_context():
        return create_access_token(identity="7")


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_logout_returns_200_and_blacklists_the_token(client, app, fake_redis):
    token = new_token(app)
    res = client.post(LOGOUT, headers=bearer(token))

    assert res.status_code == 200
    assert "odjavili" in res.get_json()["message"]
    with app.app_context():
        jti = decode_token(token)["jti"]
    assert fake_redis.get(f"jwt_blacklist:{jti}") == "1"
    assert 0 < fake_redis.ttl(f"jwt_blacklist:{jti}") <= 3600


def test_token_works_before_logout(client, app):
    assert client.get(ME, headers=bearer(new_token(app))).status_code == 200


def test_logged_out_token_is_rejected_by_login_required_routes(client, app):
    token = new_token(app)
    client.post(LOGOUT, headers=bearer(token))

    res = client.get(ME, headers=bearer(token))
    assert res.status_code == 401
    assert res.get_json() == {"error": "Sesija je završena. Prijavite se ponovo."}


def test_logged_out_token_is_rejected_by_plain_jwt_required_routes(client, app):
    # Ostale članice koriste samo @jwt_required(): i tamo odjavljen token mora da padne.
    token = new_token(app)
    client.post(LOGOUT, headers=bearer(token))

    res = client.get(LOCATIONS, headers=bearer(token))
    assert res.status_code == 401
    assert res.get_json() == {"error": "Sesija je završena. Prijavite se ponovo."}


def test_second_logout_with_the_same_token_is_401(client, app):
    token = new_token(app)
    assert client.post(LOGOUT, headers=bearer(token)).status_code == 200
    assert client.post(LOGOUT, headers=bearer(token)).status_code == 401


def test_logout_revokes_only_that_token(client, app):
    first, second = new_token(app), new_token(app)
    client.post(LOGOUT, headers=bearer(first))

    assert client.get(ME, headers=bearer(first)).status_code == 401
    assert client.get(ME, headers=bearer(second)).status_code == 200


def test_logout_requires_a_valid_token(client):
    assert client.post(LOGOUT).status_code == 401
    assert client.post(LOGOUT, headers=bearer("ovo.nije.token")).status_code == 401


def test_logout_only_accepts_post(client, app):
    assert client.get(LOGOUT, headers=bearer(new_token(app))).status_code == 405


def test_logout_is_503_when_redis_is_down(client, app, monkeypatch):
    def boom(jti, exp):
        raise RedisError("Redis ne radi")

    monkeypatch.setattr(token_blocklist, "revoke", boom)
    res = client.post(LOGOUT, headers=bearer(new_token(app)))
    assert res.status_code == 503
    assert "error" in res.get_json()
