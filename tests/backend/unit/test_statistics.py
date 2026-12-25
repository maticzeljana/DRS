from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from backend.domain import UserRole
from backend.infra.security import auth
from backend.services import statistics_service

STATS = {"users": 3, "authors": 1, "anglers": 2, "locations": 5}


def _fake_db(monkeypatch, roles, locations):
    db = MagicMock()
    db.session.execute.return_value.all.return_value = roles
    db.session.scalar.return_value = locations
    monkeypatch.setattr(statistics_service, "db", db)


def test_admins_are_not_counted_as_users(monkeypatch):
    _fake_db(monkeypatch, [("admin", 2), ("author", 1), ("angler", 2)], 5)
    assert statistics_service.get_statistics() == STATS


def test_missing_roles_are_zero(monkeypatch):
    _fake_db(monkeypatch, [("admin", 1)], 0)
    assert statistics_service.get_statistics() == {
        "users": 0, "authors": 0, "anglers": 0, "locations": 0,
    }


def _login_as(monkeypatch, role):
    user = SimpleNamespace(id=1, has_role=lambda *roles: role in roles)
    monkeypatch.setattr(auth, "_load_user", lambda: user)


def test_statistics_require_login(client):
    assert client.get("/api/admin/statistics").status_code == 401


@pytest.mark.parametrize("role", [UserRole.ANGLER, UserRole.AUTHOR])
def test_statistics_are_forbidden_for_non_admin(client, monkeypatch, role):
    _login_as(monkeypatch, role)
    assert client.get("/api/admin/statistics").status_code == 403


def test_admin_gets_statistics(client, monkeypatch):
    _login_as(monkeypatch, UserRole.ADMIN)
    monkeypatch.setattr(statistics_service, "get_statistics", lambda: STATS)
    response = client.get("/api/admin/statistics")
    assert response.status_code == 200
    assert response.get_json() == STATS
