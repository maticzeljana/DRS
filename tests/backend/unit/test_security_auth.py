from datetime import date, timedelta
from types import SimpleNamespace

import pytest
from flask import Blueprint, Flask
from flask_jwt_extended import create_access_token, decode_token

from backend.api.errors import register_error_handlers
from backend.bootstrap.extensions import jwt
from backend.domain import UserRole
from backend.infra.persistence.models import User
from backend.infra.security import auth as auth_module
from backend.infra.security.auth import current_user, login_required, register_jwt_handlers, role_required
from backend.infra.security.tokens import issue_access_token

SECRET = "test-secret-test-secret-test-secret-12"


def make_user(user_id: int, role: str) -> User:
    u = User(
        first_name="Ana", last_name="Anić", email=f"u{user_id}@example.com", password_hash="x",
        birth_date=date(2000, 1, 1), gender="female", country="Srbija", street="Ulica",
        street_number="1", role=role,
    )
    u.id = user_id
    return u


@pytest.fixture
def users(monkeypatch):
    table = {1: make_user(1, "angler"), 2: make_user(2, "author"), 3: make_user(3, "admin")}
    fake_db = SimpleNamespace(session=SimpleNamespace(get=lambda model, pk: table.get(pk)))
    monkeypatch.setattr(auth_module, "db", fake_db)
    return table


@pytest.fixture
def app(users):
    app = Flask(__name__)
    app.config.update(JWT_SECRET_KEY=SECRET, JWT_ACCESS_TOKEN_EXPIRES=timedelta(minutes=5), TESTING=True)
    jwt.init_app(app)
    register_jwt_handlers(jwt)
    errors = Blueprint("errors", __name__)
    register_error_handlers(errors)
    app.register_blueprint(errors)

    @app.get("/me")
    @login_required
    def me():
        return {"id": current_user().id, "role": current_user().role}

    @app.get("/admin")
    @role_required(UserRole.ADMIN)
    def admin_only():
        return {"ok": True}

    @app.get("/staff")
    @role_required(UserRole.ADMIN, UserRole.AUTHOR)
    def staff():
        return {"ok": True}

    return app


@pytest.fixture
def client(app):
    return app.test_client()


def bearer(app, user_id=1, **kwargs):
    with app.app_context():
        return {"Authorization": f"Bearer {create_access_token(identity=str(user_id), **kwargs)}"}


# ---- login_required -------------------------------------------------------------------

def test_valid_token_loads_user_from_db(client, app):
    res = client.get("/me", headers=bearer(app, 2))
    assert res.status_code == 200
    assert res.get_json() == {"id": 2, "role": "author"}


def test_missing_token_is_401_json(client):
    res = client.get("/me")
    assert res.status_code == 401
    assert res.get_json() == {"error": "Potrebna je prijava."}


def test_garbage_token_is_401_json(client):
    res = client.get("/me", headers={"Authorization": "Bearer ovo.nije.token"})
    assert res.status_code == 401
    assert res.get_json() == {"error": "Neispravan token."}


def test_expired_token_is_401_json(client, app):
    res = client.get("/me", headers=bearer(app, 1, expires_delta=timedelta(seconds=-1)))
    assert res.status_code == 401
    assert "istekla" in res.get_json()["error"]


def test_token_signed_with_other_secret_is_rejected(client):
    other = Flask(__name__)
    other.config["JWT_SECRET_KEY"] = "neki-sasvim-drugi-tajni-kljuc-32-znaka"
    from flask_jwt_extended import JWTManager

    JWTManager(other)
    with other.app_context():
        token = create_access_token(identity="1")
    res = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401


def test_deleted_user_with_valid_token_is_401(client, app, users):
    del users[2]
    res = client.get("/me", headers=bearer(app, 2))
    assert res.status_code == 401
    assert "ne postoji" in res.get_json()["error"]


def test_non_numeric_identity_is_401(client, app):
    with app.app_context():
        token = create_access_token(identity="abc")
    res = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401
    assert res.get_json() == {"error": "Neispravan token."}


# ---- role_required --------------------------------------------------------------------

def test_role_required_allows_matching_role(client, app):
    assert client.get("/admin", headers=bearer(app, 3)).status_code == 200


def test_role_required_forbids_other_roles_with_403(client, app):
    res = client.get("/admin", headers=bearer(app, 1))
    assert res.status_code == 403
    assert res.get_json() == {"error": "Nemate dozvolu za ovu akciju."}


def test_role_required_accepts_any_of_several_roles(client, app):
    assert client.get("/staff", headers=bearer(app, 2)).status_code == 200
    assert client.get("/staff", headers=bearer(app, 3)).status_code == 200
    assert client.get("/staff", headers=bearer(app, 1)).status_code == 403


def test_no_token_is_401_not_403(client):
    assert client.get("/admin").status_code == 401


def test_role_is_read_from_db_not_from_token(client, app, users):
    headers = bearer(app, 1)  # token izdat dok je korisnik ribolovac
    assert client.get("/admin", headers=headers).status_code == 403
    users[1].role = "admin"  # admin je u međuvremenu promenio ulogu
    assert client.get("/admin", headers=headers).status_code == 200


def test_role_required_needs_at_least_one_valid_role():
    with pytest.raises(ValueError):
        role_required()
    with pytest.raises(ValueError):
        role_required("superadmin")


# ---- tokeni ---------------------------------------------------------------------------

def test_issued_token_has_string_identity_and_no_role(app):
    with app.app_context():
        claims = decode_token(issue_access_token(5))
    assert claims["sub"] == "5"
    assert "role" not in claims


def test_issued_token_expires_after_configured_time(app):
    with app.app_context():
        claims = decode_token(issue_access_token(5))
    assert claims["exp"] - claims["iat"] == 5 * 60
