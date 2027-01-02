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
from backend.infra.redis import RedisError, token_blocklist
from backend.infra.security import auth as auth_module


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


@pytest.fixture
def logout_socket_environment(users, monkeypatch):
    """Use the same users and token blocklist for HTTP and WebSocket."""

    monkeypatch.setattr(
        auth_module,
        "db",
        websocket.db,
    )

    monkeypatch.setattr(
        websocket,
        "is_token_blacklisted",
        security.is_token_blacklisted,
    )


def logout_with_token(client, access_token):
    return client.post(
        "/api/auth/logout",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )


def test_logout_disconnects_active_socket(
    app,
    client,
    connect,
    logout_socket_environment,
):
    access_token = token(app)

    connection = connect({"token": access_token})

    assert connection.is_connected()

    response = logout_with_token(client, access_token)

    assert response.status_code == 200
    assert not connection.is_connected()


def test_logout_disconnects_all_sockets_using_same_token(
    app,
    client,
    connect,
    logout_socket_environment,
):
    access_token = token(app)

    first_tab = connect({"token": access_token})
    second_tab = connect({"token": access_token})
    third_tab = connect({"token": access_token})

    assert first_tab.is_connected()
    assert second_tab.is_connected()
    assert third_tab.is_connected()

    response = logout_with_token(client, access_token)

    assert response.status_code == 200
    assert not first_tab.is_connected()
    assert not second_tab.is_connected()
    assert not third_tab.is_connected()


def test_logout_keeps_other_token_of_same_user_connected(
    app,
    client,
    connect,
    logout_socket_environment,
):
    first_token = token(app, user_id=1)
    second_token = token(app, user_id=1)

    desktop = connect({"token": first_token})
    phone = connect({"token": second_token})

    assert desktop.is_connected()
    assert phone.is_connected()

    response = logout_with_token(client, first_token)

    assert response.status_code == 200
    assert not desktop.is_connected()
    assert phone.is_connected()

    emit_to_user(1, "new_catch", {"catch_id": 42})

    events = phone.get_received()

    assert len(events) == 1
    assert events[0]["name"] == "new_catch"
    assert events[0]["args"] == [{"catch_id": 42}]


def test_logout_keeps_other_users_connected(
    app,
    client,
    connect,
    logout_socket_environment,
):
    angler_token = token(app, user_id=1)
    author_token = token(app, user_id=2)
    admin_token = token(app, user_id=3)

    angler = connect({"token": angler_token})
    author = connect({"token": author_token})
    admin = connect({"token": admin_token})

    assert angler.is_connected()
    assert author.is_connected()
    assert admin.is_connected()

    response = logout_with_token(client, angler_token)

    assert response.status_code == 200
    assert not angler.is_connected()
    assert author.is_connected()
    assert admin.is_connected()

    emit_to_admins("role_request:new", {"id": 42})

    events = admin.get_received()

    assert len(events) == 1
    assert events[0]["name"] == "role_request:new"
    assert author.get_received() == []


def test_logout_prevents_reconnection_with_revoked_token(
    app,
    client,
    connect,
    logout_socket_environment,
):
    access_token = token(app)

    connection = connect({"token": access_token})

    assert connection.is_connected()

    response = logout_with_token(client, access_token)

    assert response.status_code == 200
    assert not connection.is_connected()

    reconnect = connect({"token": access_token})

    assert not reconnect.is_connected()


def test_failed_logout_keeps_socket_connected(
    app,
    client,
    connect,
    logout_socket_environment,
    monkeypatch,
):
    access_token = token(app)

    connection = connect({"token": access_token})

    assert connection.is_connected()

    def failing_revoke(jti, expires_at):
        raise RedisError("Redis unavailable")

    monkeypatch.setattr(
        token_blocklist,
        "revoke",
        failing_revoke,
    )

    response = logout_with_token(client, access_token)

    assert response.status_code == 503
    assert connection.is_connected()