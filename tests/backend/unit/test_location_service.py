from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from backend.domain import NotFoundError, PermissionDeniedError, UserRole
from backend.services import location_service

DATA = {
    "name": "Test",
    "latitude": 45.0,
    "longitude": 20.0,
    "water_type": "reka",
    "target_fish": ["som"],
    "season": "leto",
    "time_of_day": "zora",
    "duration": "3 sata",
    "difficulty": "beginner",
    "anglers_count": 2,
    "equipment": "Štap",
    "technique": "Plovak",
    "tags": [],
}


@pytest.fixture
def fake_db(monkeypatch):
    db = MagicMock()
    monkeypatch.setattr(location_service, "db", db)
    return db


def user(role):
    return SimpleNamespace(has_role=lambda *roles: UserRole(role) in {UserRole(r) for r in roles})


def existing(author_id=1):
    return SimpleNamespace(id=10, author_id=author_id, image_url=None)


def test_author_can_create(fake_db):
    fake_db.session.get.return_value = user("author")
    location = location_service.create(1, dict(DATA))
    assert location.author_id == 1
    fake_db.session.add.assert_called_once_with(location)
    fake_db.session.commit.assert_called_once()


def test_create_invalidates_rankings(fake_db, monkeypatch):
    invalidated = MagicMock()
    monkeypatch.setattr(location_service, "invalidate_rankings", invalidated)
    fake_db.session.get.return_value = user("author")

    location_service.create(1, dict(DATA))

    invalidated.assert_called_once_with()


@pytest.mark.parametrize("role", ["angler", "admin"])
def test_non_author_cannot_create(fake_db, role):
    fake_db.session.get.return_value = user(role)
    with pytest.raises(PermissionDeniedError):
        location_service.create(1, dict(DATA))
    fake_db.session.add.assert_not_called()


def test_unknown_user_cannot_create(fake_db):
    fake_db.session.get.return_value = None
    with pytest.raises(PermissionDeniedError):
        location_service.create(1, dict(DATA))


def test_get_missing_location(fake_db):
    fake_db.session.get.return_value = None
    with pytest.raises(NotFoundError):
        location_service.get(99)


def test_get_rejects_database_id_overflow(fake_db):
    with pytest.raises(NotFoundError):
        location_service.get(99_999_999_999)
    fake_db.session.get.assert_not_called()


def test_owner_can_update(fake_db):
    loc = existing(author_id=1)
    fake_db.session.get.return_value = loc
    location_service.update(10, 1, {"name": "Novo"})
    assert loc.name == "Novo"
    fake_db.session.commit.assert_called_once()


def test_other_user_cannot_update(fake_db):
    fake_db.session.get.return_value = existing(author_id=1)
    with pytest.raises(PermissionDeniedError):
        location_service.update(10, 2, {"name": "Novo"})
    fake_db.session.commit.assert_not_called()


def test_update_missing_location_is_not_found(fake_db):
    fake_db.session.get.return_value = None
    with pytest.raises(NotFoundError):
        location_service.update(10, 1, {"name": "Novo"})


def test_owner_can_delete(fake_db):
    loc = existing(author_id=1)
    fake_db.session.get.return_value = loc
    location_service.delete(10, 1)
    fake_db.session.delete.assert_called_once_with(loc)
    fake_db.session.commit.assert_called_once()


def test_other_user_cannot_delete(fake_db):
    fake_db.session.get.return_value = existing(author_id=1)
    with pytest.raises(PermissionDeniedError):
        location_service.delete(10, 2)
    fake_db.session.delete.assert_not_called()


def test_image_saved_for_owner(fake_db, monkeypatch):
    loc = existing(author_id=1)
    fake_db.session.get.return_value = loc
    save = MagicMock(return_value="https://x/y.png")
    monkeypatch.setattr(location_service, "save_image", save)
    location_service.set_image(10, 1, "FILE")
    save.assert_called_once_with("FILE", "locations")
    assert loc.image_url == "https://x/y.png"


def test_image_change_invalidates_rankings(fake_db, monkeypatch):
    loc = existing(author_id=1)
    invalidated = MagicMock()
    fake_db.session.get.return_value = loc
    monkeypatch.setattr(location_service, "save_image", MagicMock(return_value="https://x/y.png"))
    monkeypatch.setattr(location_service, "invalidate_rankings", invalidated)

    location_service.set_image(10, 1, "FILE")

    invalidated.assert_called_once_with()


def test_image_not_uploaded_for_other_user(fake_db, monkeypatch):
    fake_db.session.get.return_value = existing(author_id=1)
    save = MagicMock()
    monkeypatch.setattr(location_service, "save_image", save)
    with pytest.raises(PermissionDeniedError):
        location_service.set_image(10, 2, "FILE")
    save.assert_not_called()