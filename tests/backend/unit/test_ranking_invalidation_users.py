"""Brisanje korisnika i izmena profila moraju da ponište keš top lista."""
from types import SimpleNamespace
from unittest.mock import MagicMock

from backend.services import admin_user_service, user_service


def versions(redis):
    return redis.get("cache_version:top_authors"), redis.get("cache_version:popular_locations")


def test_deleting_user(monkeypatch, fake_redis):
    db = MagicMock()
    db.session.execute.return_value.rowcount = 1
    monkeypatch.setattr(admin_user_service, "db", db)
    monkeypatch.setattr(admin_user_service, "disconnect_user", lambda _: None)

    admin_user_service.delete_user(1, 2)

    assert versions(fake_redis) == ("1", "1")


def test_updating_profile(monkeypatch, fake_redis):
    monkeypatch.setattr(user_service, "db", MagicMock())
    monkeypatch.setattr(user_service, "_email_taken_by_other", lambda *_: False)
    user = SimpleNamespace(id=1, email="a@b.rs", first_name="Staro")

    data = {field: "x" for field in user_service.PROFILE_FIELDS} | {"email": "a@b.rs"}

    user_service.update_profile(user, data)

    assert versions(fake_redis) == ("1", "1")
