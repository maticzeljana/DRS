from datetime import date
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from backend.domain import ConflictError, UserRole
from backend.infra.security.passwords import verify_password
from backend.services import auth_service


def data(**override):
    d = {
        "first_name": "Ana",
        "last_name": "Anić",
        "email": "ana@example.com",
        "password": "Lozinka123",
        "birth_date": date(2000, 1, 1),
        "gender": "female",
        "country": "Srbija",
        "street": "Ulica",
        "street_number": "1",
    }
    d.update(override)
    return d


@pytest.fixture
def fake_db(monkeypatch):
    db = MagicMock()
    monkeypatch.setattr(auth_service, "db", db)
    return db


@pytest.fixture
def email_free(monkeypatch):
    monkeypatch.setattr(auth_service, "_email_exists", lambda email: False)


def test_creates_angler_with_hashed_password(fake_db, email_free):
    user = auth_service.register_user(data())

    assert user.role == UserRole.ANGLER.value
    assert user.password_hash != "Lozinka123"
    assert verify_password(user.password_hash, "Lozinka123")
    fake_db.session.add.assert_called_once_with(user)
    fake_db.session.commit.assert_called_once()


def test_role_in_input_is_ignored(fake_db, email_free):
    assert auth_service.register_user(data(role="admin")).role == "angler"


def test_existing_email_raises_conflict_and_saves_nothing(fake_db, monkeypatch):
    monkeypatch.setattr(auth_service, "_email_exists", lambda email: True)

    with pytest.raises(ConflictError):
        auth_service.register_user(data())

    fake_db.session.add.assert_not_called()
    fake_db.session.commit.assert_not_called()


def test_integrity_error_becomes_conflict_and_rolls_back(fake_db, email_free):
    fake_db.session.commit.side_effect = IntegrityError("insert", {}, Exception("duplicate"))

    with pytest.raises(ConflictError):
        auth_service.register_user(data())

    fake_db.session.rollback.assert_called_once()
