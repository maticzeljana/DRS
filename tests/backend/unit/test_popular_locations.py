
from types import SimpleNamespace

import pytest
from flask_jwt_extended import create_access_token

from backend.infra.security import auth
from backend.services import popular_location_service

URL = "/api/locations/popular"
LOCATIONS = [{"id": 1, "name": "Tisa", "average_rating": 4.5, "favorites_count": 2}]


@pytest.fixture(autouse=True)
def existing_user(monkeypatch):
    session = SimpleNamespace(get=lambda model, pk: SimpleNamespace(id=1))
    monkeypatch.setattr(auth, "db", SimpleNamespace(session=session))


@pytest.fixture
def calls(monkeypatch):
    seen = []

    def fake(limit):
        seen.append(limit)
        return LOCATIONS

    monkeypatch.setattr(popular_location_service, "get_popular_locations", fake)
    return seen


@pytest.fixture
def headers(app):
    with app.app_context():
        return {"Authorization": f"Bearer {create_access_token(identity='1')}"}


def test_requires_login(client):
    assert client.get(URL).status_code == 401


def test_returns_locations_and_caches_them(client, headers, calls):
    first = client.get(URL, headers=headers)
    second = client.get(URL, headers=headers)

    assert first.status_code == 200
    assert first.get_json() == second.get_json() == LOCATIONS
    assert calls == [10]


def test_rejects_bad_limit(client, headers, calls):
    assert client.get(f"{URL}?limit=0", headers=headers).status_code == 400
    assert calls == []


def test_each_limit_has_its_own_entry(client, headers, calls):
    client.get(URL, headers=headers)
    client.get(f"{URL}?limit=3", headers=headers)

    assert calls == [10, 3]
