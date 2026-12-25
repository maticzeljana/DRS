
from types import SimpleNamespace

import pytest
from flask_jwt_extended import create_access_token

from backend.infra.security import auth
from backend.services import author_ranking_service

URL = "/api/authors/top"
AUTHORS = [
    {"author_id": 2, "first_name": "Ana", "last_name": "Anić",
     "average_rating": 4.5, "rated_locations": 2}
]


@pytest.fixture(autouse=True)
def existing_user(monkeypatch):
    session = SimpleNamespace(get=lambda model, pk: SimpleNamespace(id=1))
    monkeypatch.setattr(auth, "db", SimpleNamespace(session=session))


@pytest.fixture
def calls(monkeypatch):
    seen = []

    def fake(limit):
        seen.append(limit)
        return AUTHORS

    monkeypatch.setattr(author_ranking_service, "get_top_authors", fake)
    return seen


@pytest.fixture
def headers(app):
    with app.app_context():
        return {"Authorization": f"Bearer {create_access_token(identity='1')}"}


def test_requires_login(client):
    assert client.get(URL).status_code == 401


def test_returns_authors_and_caches_them(client, headers, calls):
    first = client.get(URL, headers=headers)
    second = client.get(URL, headers=headers)

    assert first.status_code == 200
    assert first.get_json() == second.get_json() == AUTHORS
    assert calls == [5]


def test_each_limit_has_its_own_entry(client, headers, calls):
    client.get(URL, headers=headers)
    client.get(f"{URL}?limit=3", headers=headers)

    assert calls == [5, 3]


@pytest.mark.parametrize("value", ["0", "51", "-1", "abc", ""])
def test_rejects_bad_limit(client, headers, calls, value):
    response = client.get(f"{URL}?limit={value}", headers=headers)

    assert response.status_code == 400
    assert "error" in response.get_json()
    assert calls == []


def test_invalidate_rankings_clears_top_authors_and_popular(monkeypatch):
    invalidated = []
    monkeypatch.setattr(
        author_ranking_service, "invalidate", lambda *namespaces: invalidated.append(namespaces)
    )

    author_ranking_service.invalidate_rankings()

    assert invalidated == [("top_authors", "popular_locations")]
