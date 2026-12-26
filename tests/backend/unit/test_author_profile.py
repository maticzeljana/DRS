from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from flask_jwt_extended import create_access_token

from backend.domain import NotFoundError
from backend.infra.security import auth
from backend.services import author_profile_service


@pytest.fixture(autouse=True)
def existing_user(monkeypatch):
    session = SimpleNamespace(get=lambda model, pk: SimpleNamespace(id=1))
    monkeypatch.setattr(auth, "db", SimpleNamespace(session=session))


@pytest.fixture
def headers(app):
    with app.app_context():
        return {"Authorization": f"Bearer {create_access_token(identity='1')}"}


def test_requires_login(client):
    assert client.get("/api/authors/5").status_code == 401


def test_returns_only_public_fields(client, headers, monkeypatch):
    profile = {
        "id": 5, "first_name": "Ana", "last_name": "Anić", "country": "Srbija",
        "image_url": None, "joined_at": datetime(2026, 3, 15, tzinfo=timezone.utc),
        "locations_count": 0, "average_rating": None, "biggest_catch": None,
        "locations": [], "email": "tajno@example.com",
    }
    monkeypatch.setattr(author_profile_service, "get_profile", lambda author, viewer: profile)

    response = client.get("/api/authors/5", headers=headers)

    assert response.status_code == 200
    assert response.get_json()["joined_at"].startswith("2026-03-15")
    assert "email" not in response.get_json()


@pytest.mark.parametrize("role", [None, "angler"])
def test_missing_user_and_non_author_are_not_found(app, monkeypatch, role):
    user = None if role is None else SimpleNamespace(has_role=lambda *roles: False)
    session = SimpleNamespace(get=lambda model, pk: user)
    monkeypatch.setattr(author_profile_service, "db", SimpleNamespace(session=session))

    with app.app_context(), pytest.raises(NotFoundError):
        author_profile_service.get_profile(5, 1)


def test_too_large_id_is_not_found(app):
    with app.app_context(), pytest.raises(NotFoundError):
        author_profile_service.get_profile(99_999_999_999, 1)
