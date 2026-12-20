from datetime import date
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from backend.domain import ConflictError
from backend.infra.media import ImageUploadError, ImageValidationError
from backend.infra.persistence.models import User
from backend.services import user_service


@pytest.fixture
def user():
    u = User(
        first_name="Ana", last_name="Anić", email="ana@example.com", password_hash="tajni-hes",
        birth_date=date(2000, 1, 1), gender="female", country="Srbija", street="Ulica",
        street_number="1", role="author", image_url="https://stara.slika/a.png",
    )
    u.id = 7
    return u


@pytest.fixture
def fake_db(monkeypatch):
    db = MagicMock()
    monkeypatch.setattr(user_service, "db", db)
    return db


@pytest.fixture
def email_free(monkeypatch):
    monkeypatch.setattr(user_service, "_email_taken_by_other", lambda email, user_id: False)


def data(**override):
    d = {
        "first_name": "Marija", "last_name": "Marić", "email": "marija@example.com",
        "birth_date": date(1995, 5, 5), "gender": "other", "country": "Hrvatska",
        "street": "Nova", "street_number": "22b",
    }
    d.update(override)
    return d


def test_update_profile_changes_every_profile_field_and_commits(user, fake_db, email_free):
    result = user_service.update_profile(user, data())

    assert result is user
    assert (user.first_name, user.last_name, user.email) == ("Marija", "Marić", "marija@example.com")
    assert (user.birth_date, user.gender) == (date(1995, 5, 5), "other")
    assert (user.country, user.street, user.street_number) == ("Hrvatska", "Nova", "22b")
    fake_db.session.commit.assert_called_once()


def test_update_profile_never_touches_role_password_or_image(user, fake_db, email_free):
    user_service.update_profile(user, data(role="admin", password_hash="x", image_url="http://x"))

    assert user.role == "author"
    assert user.password_hash == "tajni-hes"
    assert user.image_url == "https://stara.slika/a.png"


def test_email_used_by_another_account_is_a_conflict(user, fake_db, monkeypatch):
    monkeypatch.setattr(user_service, "_email_taken_by_other", lambda email, user_id: True)

    with pytest.raises(ConflictError):
        user_service.update_profile(user, data())

    fake_db.session.commit.assert_not_called()
    assert user.first_name == "Ana"  # ništa nije promenjeno


def test_conflict_check_excludes_the_user_themselves(user, fake_db, monkeypatch):
    seen = {}
    monkeypatch.setattr(
        user_service, "_email_taken_by_other",
        lambda email, user_id: seen.update(email=email, user_id=user_id) or False,
    )
    user_service.update_profile(user, data(email="ana@example.com"))
    assert seen == {"email": "ana@example.com", "user_id": 7}


def test_integrity_error_becomes_conflict_and_rolls_back(user, fake_db, email_free):
    fake_db.session.commit.side_effect = IntegrityError("update", {}, Exception("duplicate"))

    with pytest.raises(ConflictError):
        user_service.update_profile(user, data())

    fake_db.session.rollback.assert_called_once()


def test_set_profile_image_uploads_to_profiles_folder(user, fake_db, monkeypatch):
    upload = MagicMock(return_value="https://cdn/nova.png")
    monkeypatch.setattr(user_service, "save_image", upload)
    file = object()

    result = user_service.set_profile_image(user, file)

    upload.assert_called_once_with(file, "profiles")
    assert result.image_url == "https://cdn/nova.png"
    fake_db.session.commit.assert_called_once()


@pytest.mark.parametrize("error", [ImageValidationError("Fajl nije ispravna slika."), ImageUploadError("x")])
def test_failed_upload_keeps_the_old_image_and_does_not_commit(user, fake_db, monkeypatch, error):
    monkeypatch.setattr(user_service, "save_image", MagicMock(side_effect=error))

    with pytest.raises(type(error)):
        user_service.set_profile_image(user, object())

    assert user.image_url == "https://stara.slika/a.png"
    fake_db.session.commit.assert_not_called()


def test_remove_profile_image(user, fake_db):
    assert user_service.remove_profile_image(user).image_url is None
    fake_db.session.commit.assert_called_once()
