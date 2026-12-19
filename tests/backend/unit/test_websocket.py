from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token, create_refresh_token
from redis.exceptions import ConnectionError

from backend.api import websocket
from backend.bootstrap.extensions import socketio
from backend.domain import UserRole
from backend.infra.persistence.models import User
from backend.infra.websocket import emit_to_admins, emit_to_room, emit_to_user
from backend.infra.websocket import security


@pytest.fixture
def users(monkeypatch):
    table = {}
    for user_id, role in enumerate((UserRole.ANGLER, UserRole.AUTHOR, UserRole.ADMIN), 1):
        table[user_id] = User(id=user_id, role=role)

    monkeypatch.setattr(websocket, "db", SimpleNamespace(
        session=SimpleNamespace(get=lambda model, pk: table.get(pk))
    ))
    monkeypatch.setattr(websocket, "is_token_blacklisted", lambda jti: False)
    return table


@pytest.fixture
def connect(app, users):
    clients = []

    def open_socket(auth=None):
        client = socketio.test_client(app, auth=auth)
        clients.append(client)
        return client

    yield open_socket

    for client in clients:
        if client.is_connected():
            client.disconnect()


def token(app, user_id=1, **kwargs):
    with app.app_context():
        return create_access_token(identity=str(user_id), **kwargs)


@pytest.mark.parametrize("auth", [None, {}, [], {"token": 123}, {"token": "invalid"}])
def test_rejects_missing_or_invalid_token(connect, auth):
    assert not connect(auth).is_connected()


def test_accepts_valid_token(connect, app):
    assert connect({"token": token(app)}).is_connected()


def test_rejects_expired_token(connect, app):
    expired = token(app, expires_delta=timedelta(seconds=-5))
    assert not connect({"token": expired}).is_connected()


def test_rejects_refresh_token(connect, app):
    with app.app_context():
        refresh = create_refresh_token(identity="1")
    assert not connect({"token": refresh}).is_connected()


def test_rejects_token_signed_with_other_secret(connect):
    other = Flask(__name__)
    other.config["JWT_SECRET_KEY"] = "other-secret-for-false-token-test-123"
    JWTManager(other)
    assert not connect({"token": token(other)}).is_connected()


@pytest.mark.parametrize("identity", ["not-a-number", "999"])
def test_rejects_invalid_or_deleted_user(connect, app, identity):
    assert not connect({"token": token(app, identity)}).is_connected()


def test_rejects_blacklisted_token(connect, app, monkeypatch):
    monkeypatch.setattr(websocket, "is_token_blacklisted", lambda jti: True)
    assert not connect({"token": token(app)}).is_connected()


def test_rejects_when_redis_unavailable(connect, app, monkeypatch):
    def unavailable(jti):
        raise ConnectionError("unavailable")

    monkeypatch.setattr(websocket, "is_token_blacklisted", unavailable)
    assert not connect({"token": token(app)}).is_connected()


def test_blacklist_uses_agreed_redis_key(app, fake_redis):
    with app.app_context():
        assert not security.is_token_blacklisted("abc")

        fake_redis.set("jwt_blacklist:abc", "1", ex=60)

        assert security.is_token_blacklisted("abc")

        fake_redis.delete("jwt_blacklist:abc")

        assert not security.is_token_blacklisted("abc")


def test_shared_blacklist_redis_failure(
    app, monkeypatch
):
    client = MagicMock()

    client.exists.side_effect = ConnectionError(
        "Redis unavailable"
    )

    monkeypatch.setattr(
        security.token_blocklist,
        "get_redis",
        lambda: client,
    )

    with app.app_context():
        with pytest.raises(ConnectionError):
            security.is_token_blacklisted("abc")


def test_admin_room_reads_role_from_db(connect, app, users):
    angler = connect({"token": token(app, 1, additional_claims={"role": "admin"}), "role": "admin"})
    author = connect({"token": token(app, 2)})
    administrator = connect({"token": token(app, 3)})
    payload = {"id": 42}
    emit_to_admins("role_request:new", payload)
    assert administrator.get_received() == [
        {"name": "role_request:new", "args": [payload], "namespace": "/"}
    ]
    assert angler.get_received() == []
    assert author.get_received() == []


def test_client_cannot_join_admin_room(connect, app):
    angler = connect({"token": token(app)})
    angler.emit("join_room", {"room": "admins"})
    emit_to_room("admins", "role_request:new", {"id": 1})
    assert angler.get_received() == []


def test_user_room_reaches_all_connections_of_same_user(connect, app):
    a = connect({"token": token(app, 1)})
    b = connect({"token": token(app, 1)})
    other = connect({"token": token(app, 2)})
    emit_to_user(1, "test:event", {"ok": True})
    assert a.get_received()[0]["args"] == [{"ok": True}]
    assert b.get_received()[0]["args"] == [{"ok": True}]
    assert other.get_received() == []


def test_disconnect_removes_socket_from_room(connect, app):
    admin = connect({"token": token(app, 3)})
    assert len(list(socketio.server.manager.get_participants("/", "admins"))) == 1
    admin.disconnect()
    assert list(socketio.server.manager.get_participants("/", "admins")) == []
