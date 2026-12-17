from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest
from flask_jwt_extended import create_access_token

from backend.infra.persistence.models import User
from backend.infra.security import auth as auth_module

URL = "/api/users/me"


@pytest.fixture
def table(monkeypatch):
    user = User(
        first_name="Ana", last_name="Anić", email="ana@example.com", password_hash="tajni-hes",
        birth_date=date(2000, 1, 1), gender="female", country="Srbija", street="Ulica",
        street_number="1", role="author",
    )
    user.id = 7
    user.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows = {7: user}
    fake_db = SimpleNamespace(session=SimpleNamespace(get=lambda model, pk: rows.get(pk)))
    monkeypatch.setattr(auth_module, "db", fake_db)
    return rows


def headers(app, user_id):
    with app.app_context():
        return {"Authorization": f"Bearer {create_access_token(identity=str(user_id))}"}


def test_me_returns_current_user(client, app, table):
    res = client.get(URL, headers=headers(app, 7))
    body = res.get_json()
    assert res.status_code == 200
    assert body["id"] == 7 and body["email"] == "ana@example.com" and body["role"] == "author"
    assert "password_hash" not in body and "password" not in body


def test_me_reflects_role_change_in_db(client, app, table):
    table[7].role = "admin"
    assert client.get(URL, headers=headers(app, 7)).get_json()["role"] == "admin"


def test_me_without_token_is_401(client, table):
    res = client.get(URL)
    assert res.status_code == 401
    assert res.get_json() == {"error": "Potrebna je prijava."}


def test_me_with_token_of_deleted_user_is_401(client, app, table):
    assert client.get(URL, headers=headers(app, 99)).status_code == 401


def test_me_rejects_other_methods(client, app, table):
    assert client.post(URL, headers=headers(app, 7)).status_code == 405
