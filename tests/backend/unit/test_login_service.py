from datetime import date

import pytest
from flask_jwt_extended import decode_token

from backend.domain import AuthenticationError
from backend.infra.persistence.models import User
from backend.infra.security.passwords import hash_password
from backend.services import auth_service


@pytest.fixture
def user():
    u = User(
        first_name="Ana", last_name="Anić", email="ana@example.com",
        password_hash=hash_password("Lozinka123"), birth_date=date(2000, 1, 1),
        gender="female", country="Srbija", street="Ulica", street_number="1", role="author",
    )
    u.id = 7
    return u


@pytest.fixture
def db_with_user(monkeypatch, user):
    monkeypatch.setattr(
        auth_service, "_find_user", lambda email: user if email == "ana@example.com" else None
    )


def test_correct_credentials_return_user_and_token(app, db_with_user, user):
    with app.app_context():
        result_user, token = auth_service.login_user("ana@example.com", "Lozinka123")
        claims = decode_token(token)

    assert result_user is user
    assert claims["sub"] == "7"


def test_token_does_not_contain_role(app, db_with_user):
    with app.app_context():
        _, token = auth_service.login_user("ana@example.com", "Lozinka123")
        claims = decode_token(token)
    assert "role" not in claims


def test_wrong_password_is_rejected(app, db_with_user):
    with app.app_context(), pytest.raises(AuthenticationError) as exc:
        auth_service.login_user("ana@example.com", "pogresna")
    assert exc.value.message == auth_service.INVALID_CREDENTIALS


def test_unknown_email_gives_the_same_message(app, db_with_user):
    with app.app_context(), pytest.raises(AuthenticationError) as exc:
        auth_service.login_user("nema@example.com", "Lozinka123")
    assert exc.value.message == auth_service.INVALID_CREDENTIALS


def test_unknown_email_still_verifies_a_hash(app, db_with_user, monkeypatch):
    # Da vreme odgovora ne otkriva da li imejl postoji.
    calls = []
    real = auth_service.verify_password
    monkeypatch.setattr(
        auth_service, "verify_password", lambda h, p: calls.append(h) or real(h, p)
    )
    with app.app_context(), pytest.raises(AuthenticationError):
        auth_service.login_user("nema@example.com", "x")
    assert len(calls) == 1


def test_password_is_case_sensitive(app, db_with_user):
    with app.app_context(), pytest.raises(AuthenticationError):
        auth_service.login_user("ana@example.com", "lozinka123")
