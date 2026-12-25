from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from backend.domain import NotFoundError, PermissionDeniedError
from backend.infra.persistence.models.favorite import Favorite
from backend.infra.persistence.models.rating import Rating
from backend.services import rating_service


@pytest.fixture
def fake_db(monkeypatch):
    db = MagicMock()
    monkeypatch.setattr(rating_service, "db", db)
    return db


def lookup(location=None, rating=None, favorite=None):
    """db.session.get(Model, key) vraća lokaciju, ocenu ili omiljenu u zavisnosti od modela."""

    def get(model, key):
        return {"Location": location, "Rating": rating, "Favorite": favorite}[model.__name__]

    return get


def location(author_id=1):
    return SimpleNamespace(id=10, author_id=author_id)


def test_new_rating_is_added(fake_db):
    fake_db.session.get.side_effect = lookup(location=location(author_id=1))
    rating_service.set_rating(10, 2, 4)
    added = fake_db.session.add.call_args.args[0]
    assert (added.user_id, added.location_id, added.value) == (2, 10, 4)
    fake_db.session.commit.assert_called_once()


def test_existing_rating_is_changed_not_duplicated(fake_db):
    existing = SimpleNamespace(value=2)
    fake_db.session.get.side_effect = lookup(location=location(1), rating=existing)
    rating_service.set_rating(10, 2, 5)
    assert existing.value == 5
    fake_db.session.add.assert_not_called()
    fake_db.session.commit.assert_called_once()


def test_rating_change_invalidates_rankings(fake_db, monkeypatch):
    existing = SimpleNamespace(value=2)
    invalidated = MagicMock()
    monkeypatch.setattr(rating_service, "invalidate_rankings", invalidated)
    fake_db.session.get.side_effect = lookup(location=location(1), rating=existing)

    rating_service.set_rating(10, 2, 5)

    invalidated.assert_called_once_with()


def test_author_cannot_rate_own_location(fake_db):
    fake_db.session.get.side_effect = lookup(location=location(author_id=2))
    with pytest.raises(PermissionDeniedError):
        rating_service.set_rating(10, 2, 5)
    fake_db.session.add.assert_not_called()


def test_rating_missing_location(fake_db):
    fake_db.session.get.side_effect = lookup(location=None)
    with pytest.raises(NotFoundError):
        rating_service.set_rating(10, 2, 5)


def test_rating_race_falls_back_to_update(fake_db):
    # Prvi commit pukne zbog istovremenog upisa, pa se ocena menja.
    existing = SimpleNamespace(value=1)
    calls = {"n": 0}

    def get(model, key):
        if model.__name__ == "Location":
            return location(1)
        calls["n"] += 1
        return None if calls["n"] == 1 else existing

    fake_db.session.get.side_effect = get
    fake_db.session.commit.side_effect = [IntegrityError("x", {}, Exception()), None]
    rating_service.set_rating(10, 2, 5)
    fake_db.session.rollback.assert_called_once()
    assert existing.value == 5


def test_remove_rating(fake_db):
    existing = SimpleNamespace()
    fake_db.session.get.side_effect = lookup(location=location(1), rating=existing)
    rating_service.remove_rating(10, 2)
    fake_db.session.delete.assert_called_once_with(existing)


def test_remove_missing_rating_is_fine(fake_db):
    fake_db.session.get.side_effect = lookup(location=location(1), rating=None)
    rating_service.remove_rating(10, 2)
    fake_db.session.delete.assert_not_called()


def test_add_favorite(fake_db):
    fake_db.session.get.side_effect = lookup(location=location(1), favorite=None)
    rating_service.add_favorite(10, 2)
    added = fake_db.session.add.call_args.args[0]
    assert isinstance(added, Favorite) and (added.user_id, added.location_id) == (2, 10)


def test_add_favorite_twice_does_nothing(fake_db):
    fake_db.session.get.side_effect = lookup(location=location(1), favorite=SimpleNamespace())
    rating_service.add_favorite(10, 2)
    fake_db.session.add.assert_not_called()


def test_author_can_favorite_own_location(fake_db):
    fake_db.session.get.side_effect = lookup(location=location(author_id=2), favorite=None)
    rating_service.add_favorite(10, 2)
    fake_db.session.add.assert_called_once()


def test_favorite_race_is_ignored(fake_db):
    fake_db.session.get.side_effect = lookup(location=location(1), favorite=None)
    fake_db.session.commit.side_effect = IntegrityError("x", {}, Exception())
    rating_service.add_favorite(10, 2)
    fake_db.session.rollback.assert_called_once()


def test_remove_favorite(fake_db):
    existing = SimpleNamespace()
    fake_db.session.get.side_effect = lookup(location=location(1), favorite=existing)
    rating_service.remove_favorite(10, 2)
    fake_db.session.delete.assert_called_once_with(existing)


def test_favorite_missing_location(fake_db):
    fake_db.session.get.side_effect = lookup(location=None)
    with pytest.raises(NotFoundError):
        rating_service.add_favorite(10, 2)