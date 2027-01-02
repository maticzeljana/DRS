from datetime import date
import os

import pytest
from flask import Flask
from flask_jwt_extended import create_access_token

from backend.api import api
from backend.bootstrap.extensions import db, jwt
from backend.domain import NotFoundError, UserRole
from backend.domain.role_request_status import RoleRequestStatus
from backend.infra.persistence.models import User
from backend.infra.persistence.models.role_request import RoleRequest
from backend.infra.security.auth import register_jwt_handlers
from backend.services import role_request_service
from unittest.mock import MagicMock

from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError

from datetime import datetime, timedelta, timezone

from backend.infra.persistence.models.role_request_email import (
    RoleRequestEmail,
)
from backend.worker import role_request_email_worker

from backend.domain import Difficulty
from backend.infra.persistence.models.location import Location
from backend.infra.persistence.models.comment import Comment
from backend.services import comment_service

URL = "/api/role-requests"
MY_URL = f"{URL}/me"

POSTGRES_URL = os.getenv("DRS_TEST_POSTGRES_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Requires an explicitly configured PostgreSQL test database.",
)


@pytest.fixture
def app():
    """Create an isolated application and database for each test."""

    app = Flask(__name__)

    app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI=POSTGRES_URL,
        JWT_SECRET_KEY="test-secret-test-secret-test-secret-12",
    )

    db.init_app(app)
    jwt.init_app(app)
    register_jwt_handlers(jwt)

    app.register_blueprint(api)

    with app.app_context():
        assert db.engine.dialect.name == "postgresql"
        db.session.execute(delete(User))
        db.session.commit()

        for user_id, role in [
            (1, UserRole.ANGLER),
            (2, UserRole.AUTHOR),
            (3, UserRole.ADMIN),
            (4, UserRole.ANGLER),
        ]:
            user = User(
                id=user_id,
                first_name="Test",
                last_name="User",
                email=f"user{user_id}@example.com",
                password_hash="test-password-hash",
                birth_date=date(2000, 1, 1),
                gender="female",
                country="Srbija",
                street="Test ulica",
                street_number="1",
                role=role.value,
            )

            db.session.add(user)

        db.session.commit()

    yield app

    with app.app_context():
        db.session.remove()
        db.session.execute(delete(User))
        db.session.commit()
        db.engine.dispose()


def headers(app, user_id=1):
    """Generate a valid JWT for a test user."""

    with app.app_context():
        token = create_access_token(
            identity=str(user_id)
        )

    return {"Authorization": f"Bearer {token}"}


def test_angler_can_submit_request(client, app):
    response = client.post(
        URL,
        headers=headers(app),
    )

    assert response.status_code == 201

    body = response.get_json()

    assert body["id"] is not None
    assert body["user_id"] == 1
    assert body["status"] == "pending"
    assert body["reject_reason"] is None
    assert body["created_at"] is not None

    with app.app_context():
        assert RoleRequest.query.count() == 1

        user = db.session.get(User, 1)

        assert user.role == UserRole.ANGLER.value


def test_user_without_request_receives_null(client, app):
    response = client.get(
        MY_URL,
        headers=headers(app),
    )

    assert response.status_code == 200
    assert response.is_json
    assert response.get_json() is None


def test_duplicate_pending_request_is_rejected(client, app):
    auth = headers(app)

    first = client.post(URL, headers=auth)
    second = client.post(URL, headers=auth)

    assert first.status_code == 201
    assert second.status_code == 409

    with app.app_context():
        assert RoleRequest.query.count() == 1


@pytest.mark.parametrize("user_id", [2, 3])
def test_non_angler_cannot_submit_request(client, app, user_id):
    response = client.post(
        URL,
        headers=headers(app, user_id),
    )

    assert response.status_code == 403

    with app.app_context():
        assert RoleRequest.query.count() == 0


def test_user_can_resubmit_after_rejection(client, app):
    auth = headers(app)

    first = client.post(URL, headers=auth)

    assert first.status_code == 201

    request_id = first.get_json()["id"]

    with app.app_context():
        role_request = db.session.get(
            RoleRequest,
            request_id,
        )

        role_request.status = RoleRequestStatus.REJECTED.value
        role_request.reject_reason = "Test rejection reason"

        db.session.commit()

    rejected = client.get(MY_URL, headers=auth)

    assert rejected.status_code == 200
    assert rejected.get_json()["status"] == "rejected"
    assert (
        rejected.get_json()["reject_reason"]
        == "Test rejection reason"
    )

    second = client.post(URL, headers=auth)

    assert second.status_code == 201
    assert second.get_json()["id"] != request_id
    assert second.get_json()["status"] == "pending"
    assert second.get_json()["reject_reason"] is None

    latest = client.get(MY_URL, headers=auth)

    assert latest.status_code == 200
    assert latest.get_json()["id"] == second.get_json()["id"]

    with app.app_context():
        assert RoleRequest.query.count() == 2

        assert RoleRequest.query.filter_by(
            status=RoleRequestStatus.PENDING.value
        ).count() == 1


def test_user_can_only_access_own_request(client, app):
    first = client.post(
        URL,
        headers=headers(app, 1),
    )

    second = client.post(
        URL,
        headers=headers(app, 4),
    )

    assert first.status_code == 201
    assert second.status_code == 201

    response = client.get(
        MY_URL,
        headers=headers(app, 1),
    )

    assert response.status_code == 200
    assert response.get_json()["user_id"] == 1
    assert response.get_json()["id"] == first.get_json()["id"]


def test_client_cannot_control_user_id_or_status(client, app):
    response = client.post(
        URL,
        headers=headers(app, 1),
        json={
            "user_id": 4,
            "status": "approved",
        },
    )

    assert response.status_code == 201

    body = response.get_json()

    assert body["user_id"] == 1
    assert body["status"] == "pending"


@pytest.mark.parametrize(
    "method, url",
    [
        ("POST", URL),
        ("GET", MY_URL),
    ],
)
def test_authentication_is_required(client, method, url):
    response = client.open(url, method=method)

    assert response.status_code == 401


@pytest.mark.parametrize(
    "method, url",
    [
        ("POST", URL),
        ("GET", MY_URL),
    ],
)
def test_deleted_user_cannot_access_routes(client, app, method, url):
    response = client.open(
        url,
        method=method,
        headers=headers(app, 999),
    )

    assert response.status_code == 401


def test_invalid_status_is_rejected():
    with pytest.raises(ValueError):
        RoleRequest(
            user_id=1,
            status="invalid_status",
        )


def test_service_rejects_nonexistent_user(app):
    with app.app_context():
        with pytest.raises(NotFoundError):
            role_request_service.submit_request(999)

        assert RoleRequest.query.count() == 0


def test_failed_commit_rolls_back(app, monkeypatch):
    with app.app_context():
        def failing_commit():
            raise RuntimeError("Simulated database failure")

        with monkeypatch.context() as patch:
            patch.setattr(
                db.session,
                "commit",
                failing_commit,
            )

            with pytest.raises(RuntimeError):
                role_request_service.submit_request(1)

        assert RoleRequest.query.count() == 0

ADMIN_URL = "/api/admin/role-requests"


def create_pending_request(client, app, user_id=1):
    response = client.post(
        URL,
        headers=headers(app, user_id),
    )

    assert response.status_code == 201

    return response.get_json()["id"]


def assert_pending_request(app, request_id):
    with app.app_context():
        request = db.session.get(RoleRequest, request_id)
        user = db.session.get(User, request.user_id)

        assert request.status == "pending"
        assert request.reject_reason is None
        assert user.role == "angler"

        assert RoleRequestEmail.query.filter_by(
            role_request_id=request_id,
        ).count() == 0


def test_admin_lists_only_pending_requests(client, app):
    pending_id = create_pending_request(client, app, 1)
    rejected_id = create_pending_request(client, app, 4)

    with app.app_context():
        rejected = db.session.get(RoleRequest, rejected_id)
        rejected.status = "rejected"
        rejected.reject_reason = "Test reason"

        approved = RoleRequest(
            user_id=4,
            status="approved",
        )

        db.session.add(approved)

        user = db.session.get(User, 4)
        user.role = "author"

        db.session.commit()

    response = client.get(
        ADMIN_URL,
        headers=headers(app, 3),
    )

    assert response.status_code == 200

    body = response.get_json()

    assert len(body) == 1
    assert body[0]["id"] == pending_id
    assert body[0]["status"] == "pending"
    assert body[0]["user_id"] == 1
    assert body[0]["first_name"] == "Test"
    assert body[0]["last_name"] == "User"
    assert body[0]["email"] == "user1@example.com"


def test_admin_can_approve_request(client, app):
    request_id = create_pending_request(client, app)

    response = client.post(
        f"{ADMIN_URL}/{request_id}/approve",
        headers=headers(app, 3),
    )

    assert response.status_code == 200
    assert response.get_json()["status"] == "approved"
    assert response.get_json()["reject_reason"] is None

    with app.app_context():
        request = db.session.get(RoleRequest, request_id)
        user = db.session.get(User, 1)

        assert request.status == "approved"
        assert user.role == "author"

        notification = RoleRequestEmail.query.filter_by(
            role_request_id=request_id,
        ).one()

        assert notification.status == "pending"
        assert notification.attempts == 0
        assert notification.recipient == "user1@example.com"
        assert notification.subject == (
            "Zahtev za ulogu autora je odobren"
        )


def test_admin_can_reject_request(client, app):
    request_id = create_pending_request(client, app)

    response = client.post(
        f"{ADMIN_URL}/{request_id}/reject",
        headers=headers(app, 3),
        json={"reject_reason": "  Nedovoljno iskustva.  "},
    )

    assert response.status_code == 200
    assert response.get_json()["status"] == "rejected"
    assert response.get_json()["reject_reason"] == (
        "Nedovoljno iskustva."
    )

    with app.app_context():
        request = db.session.get(RoleRequest, request_id)
        user = db.session.get(User, 1)

        assert request.status == "rejected"
        assert user.role == "angler"

        notification = RoleRequestEmail.query.filter_by(
            role_request_id=request_id,
        ).one()

        assert notification.status == "pending"
        assert notification.attempts == 0
        assert notification.recipient == "user1@example.com"
        assert notification.subject == (
            "Zahtev za ulogu autora je odbijen"
        )
        assert "Nedovoljno iskustva." in notification.body


@pytest.mark.parametrize(
    "method, suffix",
    [
        ("GET", ""),
        ("POST", "/{request_id}/approve"),
        ("POST", "/{request_id}/reject"),
    ],
)
@pytest.mark.parametrize(
    "user_id, expected_status",
    [
        (None, 401),
        (1, 403),
        (2, 403),
    ],
)
def test_admin_routes_are_protected(
    client,
    app,
    method,
    suffix,
    user_id,
    expected_status,
):
    request_id = create_pending_request(client, app)

    auth = headers(app, user_id) if user_id is not None else {}

    response = client.open(
        ADMIN_URL + suffix.format(request_id=request_id),
        method=method,
        headers=auth,
    )

    assert response.status_code == expected_status
    assert_pending_request(app, request_id)


@pytest.mark.parametrize("action", ["approve", "reject"])
@pytest.mark.parametrize(
    "request_id",
    [0, 999, 2_147_483_647, 2_147_483_648, 10**30],
)
def test_nonexistent_request_returns_404(client, app, action, request_id):
    response = client.post(
        f"{ADMIN_URL}/{request_id}/{action}",
        headers=headers(app, 3),
        json={"reject_reason": "Test reason"},
    )

    assert response.status_code == 404

    with app.app_context():
        assert RoleRequestEmail.query.count() == 0


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"reject_reason": None},
        {"reject_reason": ""},
        {"reject_reason": "   "},
        {"reject_reason": "x" * 2001},
        {"reject_reason": 42},
    ],
)
def test_invalid_rejection_reason_returns_400(
    client,
    app,
    payload,
):
    request_id = create_pending_request(client, app)

    response = client.post(
        f"{ADMIN_URL}/{request_id}/reject",
        headers=headers(app, 3),
        json=payload,
    )

    assert response.status_code == 400
    assert_pending_request(app, request_id)


@pytest.mark.parametrize("first_action", ["approve", "reject"])
@pytest.mark.parametrize("second_action", ["approve", "reject"])
def test_processed_request_cannot_be_processed_again(
    client,
    app,
    first_action,
    second_action,
):
    request_id = create_pending_request(client, app)

    first = client.post(
        f"{ADMIN_URL}/{request_id}/{first_action}",
        headers=headers(app, 3),
        json={"reject_reason": "Original reason"},
    )

    assert first.status_code == 200

    second = client.post(
        f"{ADMIN_URL}/{request_id}/{second_action}",
        headers=headers(app, 3),
        json={"reject_reason": "Another reason"},
    )

    assert second.status_code == 409

    with app.app_context():
        request = db.session.get(RoleRequest, request_id)
        user = db.session.get(User, 1)

        notification = RoleRequestEmail.query.filter_by(
            role_request_id=request_id,
        ).one()

        if first_action == "approve":
            assert request.status == "approved"
            assert request.reject_reason is None
            assert user.role == "author"
            assert "odobren" in notification.subject
        else:
            assert request.status == "rejected"
            assert request.reject_reason == "Original reason"
            assert user.role == "angler"
            assert "Original reason" in notification.body

        assert RoleRequestEmail.query.count() == 1


@pytest.mark.parametrize("action", ["approve", "reject"])
def test_notification_creation_failure_rolls_back_decision(
    client,
    app,
    monkeypatch,
    action,
):
    request_id = create_pending_request(client, app)

    monkeypatch.setattr(
        role_request_service,
        "_queue_decision_email",
        MagicMock(
            side_effect=RuntimeError("Outbox creation failed"),
        ),
    )

    with app.app_context():
        with pytest.raises(RuntimeError):
            if action == "approve":
                role_request_service.approve_request(
                    3, request_id
                )
            else:
                role_request_service.reject_request(
                    3, request_id, "Test reason"
                )

    assert_pending_request(app, request_id)


@pytest.mark.parametrize("action", ["approve", "reject"])
def test_failed_admin_commit_rolls_back(
    client,
    app,
    monkeypatch,
    action,
):
    request_id = create_pending_request(client, app)

    with app.app_context():

        def failing_commit():
            db.session.flush()
            raise RuntimeError("Simulated database failure")

        with monkeypatch.context() as patch:
            patch.setattr(
                db.session,
                "commit",
                failing_commit,
            )

            with pytest.raises(RuntimeError):
                if action == "approve":
                    role_request_service.approve_request(
                        3, request_id
                    )
                else:
                    role_request_service.reject_request(
                        3, request_id, "Test reason"
                    )

    assert_pending_request(app, request_id)

def test_database_prevents_duplicate_pending_requests(app):
    with app.app_context():
        first = RoleRequest(
            user_id=1,
            status="pending",
        )

        db.session.add(first)
        db.session.commit()

        second = RoleRequest(
            user_id=1,
            status="pending",
        )

        db.session.add(second)

        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()

        assert RoleRequest.query.filter_by(
            user_id=1,
            status="pending",
        ).count() == 1


def test_database_allows_multiple_historical_requests(app):
    with app.app_context():
        db.session.add_all([
            RoleRequest(
                user_id=1,
                status="rejected",
                reject_reason="First rejection",
            ),
            RoleRequest(
                user_id=1,
                status="rejected",
                reject_reason="Second rejection",
            ),
            RoleRequest(
                user_id=1,
                status="pending",
            ),
        ])

        db.session.commit()

        assert RoleRequest.query.filter_by(
            user_id=1,
        ).count() == 3

        assert RoleRequest.query.filter_by(
            user_id=1,
            status="pending",
        ).count() == 1


@pytest.fixture
def smtp_sender(monkeypatch):
    sender = MagicMock()

    monkeypatch.setattr(
        role_request_email_worker,
        "send_email_worker",
        sender,
    )

    return sender


def create_pending_notification(client, app):
    request_id = create_pending_request(client, app)

    response = client.post(
        f"{ADMIN_URL}/{request_id}/approve",
        headers=headers(app, 3),
    )

    assert response.status_code == 200

    return request_id


def test_worker_sends_pending_notification(
    client,
    app,
    smtp_sender,
):
    request_id = create_pending_notification(client, app)

    with app.app_context():
        assert role_request_email_worker.process_next_email()

        notification = RoleRequestEmail.query.filter_by(
            role_request_id=request_id,
        ).one()

        assert notification.status == "sent"
        assert notification.attempts == 1
        assert notification.sent_at is not None
        assert notification.last_error is None

        smtp_sender.assert_called_once_with(
            to=notification.recipient,
            subject=notification.subject,
            body=notification.body,
        )

        assert not role_request_email_worker.process_next_email()

    smtp_sender.assert_called_once()


def test_worker_schedules_retry_after_failure(
    client,
    app,
    smtp_sender,
):
    request_id = create_pending_notification(client, app)

    smtp_sender.side_effect = TimeoutError("SMTP unavailable")

    with app.app_context():
        assert role_request_email_worker.process_next_email()

        notification = RoleRequestEmail.query.filter_by(
            role_request_id=request_id,
        ).one()

        assert notification.status == "pending"
        assert notification.attempts == 1
        assert notification.last_error == "TimeoutError"
        assert notification.sent_at is None

        next_attempt = notification.next_attempt_at.replace(
            tzinfo=timezone.utc,
        )

        assert next_attempt > datetime.now(timezone.utc)


def test_worker_can_retry_failed_attempt_successfully(
    client,
    app,
    smtp_sender,
):
    request_id = create_pending_notification(client, app)

    smtp_sender.side_effect = TimeoutError("SMTP unavailable")

    with app.app_context():
        assert role_request_email_worker.process_next_email()

        notification = RoleRequestEmail.query.filter_by(
            role_request_id=request_id,
        ).one()

        notification.next_attempt_at = (
            datetime.now(timezone.utc) - timedelta(seconds=1)
        )

        db.session.commit()

        smtp_sender.side_effect = None

        assert role_request_email_worker.process_next_email()

        assert notification.status == "sent"
        assert notification.attempts == 2
        assert notification.last_error is None
        assert notification.sent_at is not None

    assert smtp_sender.call_count == 2


def test_worker_marks_notification_failed_after_max_attempts(
    client,
    app,
    smtp_sender,
):
    request_id = create_pending_notification(client, app)

    smtp_sender.side_effect = TimeoutError("SMTP unavailable")

    with app.app_context():
        notification = RoleRequestEmail.query.filter_by(
            role_request_id=request_id,
        ).one()

        notification.attempts = (
            role_request_email_worker.MAX_ATTEMPTS - 1
        )

        db.session.commit()

        assert role_request_email_worker.process_next_email()

        assert notification.status == "failed"
        assert notification.attempts == (
            role_request_email_worker.MAX_ATTEMPTS
        )
        assert notification.last_error == "TimeoutError"

        assert not role_request_email_worker.process_next_email()

    smtp_sender.assert_called_once()


def test_worker_ignores_future_notifications(
    client,
    app,
    smtp_sender,
):
    request_id = create_pending_notification(client, app)

    with app.app_context():
        notification = RoleRequestEmail.query.filter_by(
            role_request_id=request_id,
        ).one()

        notification.next_attempt_at = (
            datetime.now(timezone.utc) + timedelta(hours=1)
        )

        db.session.commit()

        assert not role_request_email_worker.process_next_email()

        assert notification.status == "pending"
        assert notification.attempts == 0

    smtp_sender.assert_not_called()


def test_worker_handles_empty_outbox(app, smtp_sender):
    with app.app_context():
        assert not role_request_email_worker.process_next_email()

    smtp_sender.assert_not_called()


def test_worker_rolls_back_on_database_commit_failure(
    client,
    app,
    smtp_sender,
    monkeypatch,
):
    request_id = create_pending_notification(client, app)

    with app.app_context():

        def failing_commit():
            db.session.flush()
            raise RuntimeError("Database failure")

        with monkeypatch.context() as patch:
            patch.setattr(
                db.session,
                "commit",
                failing_commit,
            )

            with pytest.raises(RuntimeError):
                role_request_email_worker.process_next_email()

        notification = RoleRequestEmail.query.filter_by(
            role_request_id=request_id,
        ).one()

        assert notification.status == "pending"
        assert notification.attempts == 0
        assert notification.sent_at is None

    smtp_sender.assert_called_once()

def test_new_request_notifies_admins_once(client, app, monkeypatch):
    from backend.api import websocket
    from backend.bootstrap.extensions import socketio

    socketio.init_app(app, async_mode="threading")
    websocket.register_socket_handlers()
    monkeypatch.setattr(
        websocket, "is_token_blacklisted", lambda jti: False
    )

    def connect(user_id):
        token = headers(app, user_id)["Authorization"].split()[1]
        return socketio.test_client(app, auth={"token": token})

    admin = connect(3)
    angler = connect(1)

    try:
        response = client.post(URL, headers=headers(app))

        assert response.status_code == 201
        assert client.post(URL, headers=headers(app)).status_code == 409

        events = admin.get_received()

        assert len(events) == 1
        assert events[0]["name"] == "role_request:new"
        assert events[0]["args"] == [{"id": response.get_json()["id"]}]
        assert angler.get_received() == []

    finally:
        admin.disconnect()
        angler.disconnect()


def test_socket_failure_keeps_committed_request(client, app, monkeypatch):
    notify = MagicMock(side_effect=RuntimeError("socket unavailable"))

    monkeypatch.setattr(
        role_request_service, "emit_to_admins", notify
    )

    response = client.post(URL, headers=headers(app))

    assert response.status_code == 201

    notify.assert_called_once()

    assert client.get(
        MY_URL, headers=headers(app)
    ).get_json() == response.get_json()


USERS_URL = "/api/admin/users"


@pytest.mark.parametrize("user_id, expected", [(None, 401), (1, 403), (2, 403)])
def test_admin_users_access(client, app, user_id, expected):
    auth = headers(app, user_id) if user_id else {}
    assert client.get(USERS_URL, headers=auth).status_code == expected
    assert client.delete(f"{USERS_URL}/4", headers=auth).status_code == expected
    with app.app_context():
        assert db.session.get(User, 4) is not None


def test_admin_lists_all_users_and_deletes_account(client, app):
    admin = headers(app, 3)
    old_token = headers(app, 1)
    result = client.get(USERS_URL, headers=admin)
    assert result.status_code == 200
    users = result.get_json()
    assert {u["id"] for u in users} == {1, 2, 3, 4}
    assert all(set(u) == {"id", "first_name", "last_name", "email", "role"}
               for u in users)

    assert client.delete(f"{USERS_URL}/3", headers=admin).status_code == 409
    assert client.delete(f"{USERS_URL}/1", headers=admin).status_code == 204
    assert client.delete(f"{USERS_URL}/1", headers=admin).status_code == 404
    assert client.get(MY_URL, headers=old_token).status_code == 401
    remaining = client.get(USERS_URL, headers=admin).get_json()
    assert {u["id"] for u in remaining} == {2, 3, 4}

def test_delete_admin_disconnects_all_their_sockets(
    client, app, monkeypatch
):
    from backend.api import websocket
    from backend.bootstrap.extensions import socketio

    socketio.init_app(app, async_mode="threading")
    websocket.register_socket_handlers()

    monkeypatch.setattr(
        websocket,
        "is_token_blacklisted",
        lambda jti: False,
    )

    with app.app_context():
        db.session.get(User, 4).role = UserRole.ADMIN.value
        db.session.commit()

    token = headers(app, 4)["Authorization"].split()[1]
    other_token = headers(app, 3)["Authorization"].split()[1]

    first = socketio.test_client(
        app, auth={"token": token}
    )

    second = socketio.test_client(
        app, auth={"token": token}
    )

    other = socketio.test_client(
        app, auth={"token": other_token}
    )

    try:
        assert first.is_connected()
        assert second.is_connected()
        assert other.is_connected()

        response = client.delete(
            f"{USERS_URL}/4",
            headers=headers(app, 3),
        )

        assert response.status_code == 204

        assert not first.is_connected()
        assert not second.is_connected()
        assert other.is_connected()

        assert not socketio.test_client(
            app, auth={"token": token}
        ).is_connected()

    finally:
        for connection in (first, second, other):
            if connection.is_connected():
                connection.disconnect()

def test_failed_delete_keeps_sockets_connected(
    app, monkeypatch
):
    from backend.services import admin_user_service

    disconnect = MagicMock()

    monkeypatch.setattr(
        admin_user_service,
        "disconnect_user",
        disconnect,
    )

    with app.app_context():
        monkeypatch.setattr(
            db.session,
            "commit",
            MagicMock(side_effect=RuntimeError),
        )

        with pytest.raises(RuntimeError):
            admin_user_service.delete_user(3, 4)

        disconnect.assert_not_called()

        assert db.session.get(User, 4) is not None

@pytest.mark.parametrize("path", [
    "/api/locations",
    "/api/catches/mine",
    "/api/locations/1/comments",
])
def test_deleted_user_token_rejected_on_jwt_routes(
    client, app, path
):
    token = headers(app, 1)

    deleted = client.delete(
        f"{USERS_URL}/1",
        headers=headers(app, 3),
    )

    assert deleted.status_code == 204

    response = client.get(
        path,
        headers=token,
    )

    assert response.status_code == 401
    assert "ne postoji" in response.get_json()["error"]

@pytest.mark.parametrize("action", ["approve", "reject"])
def test_role_decision_notifies_only_request_owner(
    client,
    app,
    monkeypatch,
    action,
):
    from backend.api import websocket
    from backend.bootstrap.extensions import socketio

    socketio.init_app(app, async_mode="threading")
    websocket.register_socket_handlers()

    monkeypatch.setattr(
        websocket,
        "is_token_blacklisted",
        lambda jti: False,
    )

    request_id = create_pending_request(client, app)

    def connect(user_id):
        token = headers(app, user_id)["Authorization"].split()[1]
        return socketio.test_client(
            app,
            auth={"token": token},
        )

    angler = connect(1)
    author = connect(2)
    admin = connect(3)

    try:
        assert angler.is_connected()
        assert author.is_connected()
        assert admin.is_connected()

        response = client.post(
            f"{ADMIN_URL}/{request_id}/{action}",
            headers=headers(app, 3),
            json={"reject_reason": "Test reason"},
        )

        assert response.status_code == 200

        events = angler.get_received()

        assert len(events) == 1
        assert events[0]["name"] == "role_request:decided"
        assert events[0]["args"] == [{"id": request_id}]

        assert author.get_received() == []
        assert admin.get_received() == []

    finally:
        for connection in (angler, author, admin):
            if connection.is_connected():
                connection.disconnect()


@pytest.mark.parametrize(
    "action, expected_status, expected_role",
    [
        ("approve", "approved", "author"),
        ("reject", "rejected", "angler"),
    ],
)
def test_role_decision_socket_failure_keeps_committed_decision(
    client,
    app,
    monkeypatch,
    action,
    expected_status,
    expected_role,
):
    request_id = create_pending_request(client, app)

    notify = MagicMock(
        side_effect=RuntimeError("Socket unavailable"),
    )

    monkeypatch.setattr(
        role_request_service,
        "emit_to_user",
        notify,
    )

    response = client.post(
        f"{ADMIN_URL}/{request_id}/{action}",
        headers=headers(app, 3),
        json={"reject_reason": "Test reason"},
    )

    assert response.status_code == 200
    assert response.get_json()["status"] == expected_status

    notify.assert_called_once_with(
        1,
        "role_request:decided",
        {"id": request_id},
    )

    with app.app_context():
        request = db.session.get(RoleRequest, request_id)
        user = db.session.get(User, 1)

        assert request.status == expected_status
        assert user.role == expected_role

        notification = RoleRequestEmail.query.filter_by(
            role_request_id=request_id,
        ).one()

        assert notification.status == "pending"


@pytest.mark.parametrize("action", ["approve", "reject"])
def test_role_decision_does_not_notify_when_commit_fails(
    client,
    app,
    monkeypatch,
    action,
):
    request_id = create_pending_request(client, app)

    notify = MagicMock()

    monkeypatch.setattr(
        role_request_service,
        "emit_to_user",
        notify,
    )

    with app.app_context():
        with monkeypatch.context() as patch:
            patch.setattr(
                db.session,
                "commit",
                MagicMock(
                    side_effect=RuntimeError("Database failure"),
                ),
            )

            with pytest.raises(RuntimeError, match="Database failure"):
                if action == "approve":
                    role_request_service.approve_request(
                        3,
                        request_id,
                    )
                else:
                    role_request_service.reject_request(
                        3,
                        request_id,
                        "Test reason",
                    )

        notify.assert_not_called()

        request = db.session.get(RoleRequest, request_id)
        user = db.session.get(User, 1)

        assert request.status == "pending"
        assert user.role == "angler"

        assert RoleRequestEmail.query.filter_by(
            role_request_id=request_id,
        ).count() == 0

# ---------------------------------------------------------------------------
# Comment email outbox
# ---------------------------------------------------------------------------


@pytest.fixture
def comment_location(app):
    """Create a location owned by the existing test author."""

    with app.app_context():
        location = Location(
            author_id=2,
            name="Srebrno jezero",
            latitude=45.25,
            longitude=19.83,
            water_type="river",
            target_fish=["Šaran"],
            season="summer",
            time_of_day="morning",
            duration="2h",
            difficulty=next(iter(Difficulty)).value,
            anglers_count=2,
            equipment="Štap",
            technique="Plovak",
            tags=[],
        )

        db.session.add(location)
        db.session.commit()

        return location.id


def create_comment_notification(location_id):
    """Create a comment and return its persisted outbox notification."""

    comment = comment_service.create(
        user_id=1,
        location_id=location_id,
        data={
            "title": "Odlična lokacija",
            "text": "Danas sam ovde ulovio šarana.",
        },
    )

    notification = RoleRequestEmail.query.filter_by(
        comment_id=comment.id,
    ).one()

    return comment, notification


def make_comment_email_due(notification):
    """Make a pending notification immediately eligible for retry."""

    notification.next_attempt_at = (
        datetime.now(timezone.utc) - timedelta(seconds=1)
    )

    db.session.commit()


def test_comment_email_creates_pending_notification(
    app,
    comment_location,
):
    with app.app_context():
        comment, notification = create_comment_notification(
            comment_location
        )

        assert notification.comment_id == comment.id
        assert notification.role_request_id is None
        assert notification.recipient == "user2@example.com"

        assert notification.status == "pending"
        assert notification.attempts == 0
        assert notification.last_error is None
        assert notification.sent_at is None
        assert notification.next_attempt_at is not None

        assert "Srebrno jezero" in notification.subject
        assert "Test User" in notification.body
        assert "Odlična lokacija" in notification.body
        assert "Danas sam ovde ulovio šarana." in notification.body

        assert RoleRequestEmail.query.filter_by(
            comment_id=comment.id,
        ).count() == 1


def test_comment_email_worker_sends_notification(
    app,
    comment_location,
    monkeypatch,
):
    smtp_sender = MagicMock()

    monkeypatch.setattr(
        role_request_email_worker,
        "send_email_worker",
        smtp_sender,
    )

    with app.app_context():
        _, notification = create_comment_notification(
            comment_location
        )

        assert role_request_email_worker.process_next_email() is True

        db.session.refresh(notification)

        assert notification.status == "sent"
        assert notification.attempts == 1
        assert notification.sent_at is not None
        assert notification.last_error is None

        smtp_sender.assert_called_once_with(
            to=notification.recipient,
            subject=notification.subject,
            body=notification.body,
        )

        assert role_request_email_worker.process_next_email() is False
        assert smtp_sender.call_count == 1


def test_comment_email_failure_schedules_retry(
    app,
    comment_location,
    monkeypatch,
):
    smtp_sender = MagicMock(
        side_effect=ConnectionError("SMTP unavailable"),
    )

    monkeypatch.setattr(
        role_request_email_worker,
        "send_email_worker",
        smtp_sender,
    )

    with app.app_context():
        _, notification = create_comment_notification(
            comment_location
        )

        before = datetime.now(timezone.utc)

        assert role_request_email_worker.process_next_email() is True

        db.session.refresh(notification)

        assert notification.status == "pending"
        assert notification.attempts == 1
        assert notification.last_error == "ConnectionError"
        assert notification.sent_at is None

        assert notification.next_attempt_at >= (
            before + timedelta(seconds=60)
        )

        smtp_sender.assert_called_once()


def test_comment_email_retry_succeeds_after_smtp_recovery(
    app,
    comment_location,
    monkeypatch,
):
    smtp_sender = MagicMock(
        side_effect=[
            ConnectionError("SMTP unavailable"),
            None,
        ],
    )

    monkeypatch.setattr(
        role_request_email_worker,
        "send_email_worker",
        smtp_sender,
    )

    with app.app_context():
        _, notification = create_comment_notification(
            comment_location
        )

        # First attempt fails.
        assert role_request_email_worker.process_next_email() is True

        db.session.refresh(notification)

        assert notification.status == "pending"
        assert notification.attempts == 1
        assert notification.last_error == "ConnectionError"

        # Simulate expiration of the retry delay.
        make_comment_email_due(notification)

        # SMTP is available again.
        assert role_request_email_worker.process_next_email() is True

        db.session.refresh(notification)

        assert notification.status == "sent"
        assert notification.attempts == 2
        assert notification.last_error is None
        assert notification.sent_at is not None
        assert smtp_sender.call_count == 2

        # A sent notification must not be processed again.
        assert role_request_email_worker.process_next_email() is False
        assert smtp_sender.call_count == 2


def test_comment_email_fails_after_five_attempts(
    app,
    comment_location,
    monkeypatch,
):
    smtp_sender = MagicMock(
        side_effect=ConnectionError("SMTP unavailable"),
    )

    monkeypatch.setattr(
        role_request_email_worker,
        "send_email_worker",
        smtp_sender,
    )

    with app.app_context():
        _, notification = create_comment_notification(
            comment_location
        )

        for attempt in range(1, 6):
            make_comment_email_due(notification)

            before = datetime.now(timezone.utc)

            assert role_request_email_worker.process_next_email() is True

            db.session.refresh(notification)

            assert notification.attempts == attempt
            assert notification.last_error == "ConnectionError"
            assert notification.sent_at is None

            if attempt < 5:
                expected_delay = 60 * (2 ** (attempt - 1))

                assert notification.status == "pending"
                assert notification.next_attempt_at >= (
                    before + timedelta(seconds=expected_delay)
                )

        assert notification.status == "failed"
        assert notification.attempts == 5
        assert smtp_sender.call_count == 5

        assert role_request_email_worker.process_next_email() is False
        assert smtp_sender.call_count == 5


def test_comment_email_worker_skips_future_retry(
    app,
    comment_location,
    monkeypatch,
):
    smtp_sender = MagicMock()

    monkeypatch.setattr(
        role_request_email_worker,
        "send_email_worker",
        smtp_sender,
    )

    with app.app_context():
        _, notification = create_comment_notification(
            comment_location
        )

        notification.next_attempt_at = (
            datetime.now(timezone.utc) + timedelta(hours=1)
        )

        db.session.commit()

        assert role_request_email_worker.process_next_email() is False

        db.session.refresh(notification)

        assert notification.status == "pending"
        assert notification.attempts == 0
        assert notification.sent_at is None

        smtp_sender.assert_not_called()


def test_comment_email_is_deleted_with_comment(
    app,
    comment_location,
):
    with app.app_context():
        comment, notification = create_comment_notification(
            comment_location
        )

        comment_id = comment.id
        notification_id = notification.id

        comment_service.delete(
            comment_id=comment_id,
            user_id=1,
        )

        db.session.remove()

        assert db.session.get(Comment, comment_id) is None

        assert db.session.get(
            RoleRequestEmail,
            notification_id,
        ) is None


def test_comment_email_creation_failure_rolls_back_comment(
    app,
    comment_location,
    monkeypatch,
):
    queue_email = MagicMock(
        side_effect=RuntimeError("Outbox creation failed"),
    )

    monkeypatch.setattr(
        comment_service,
        "_queue_comment_email",
        queue_email,
    )

    with app.app_context():
        with pytest.raises(
            RuntimeError,
            match="Outbox creation failed",
        ):
            comment_service.create(
                user_id=1,
                location_id=comment_location,
                data={
                    "title": "Test komentar",
                    "text": "Ovaj komentar ne sme ostati u bazi.",
                },
            )

        queue_email.assert_called_once()

        db.session.remove()

        assert Comment.query.filter_by(
            location_id=comment_location,
        ).count() == 0

        assert RoleRequestEmail.query.filter(
            RoleRequestEmail.comment_id.isnot(None)
        ).count() == 0


def test_email_constraint_rejects_missing_source(app):
    with app.app_context():
        notification = RoleRequestEmail(
            role_request_id=None,
            comment_id=None,
            recipient="test@example.com",
            subject="Test notification",
            body="Notification without a source.",
        )

        db.session.add(notification)

        with pytest.raises(IntegrityError) as exc_info:
            db.session.commit()

        db.session.rollback()

        assert (
            exc_info.value.orig.diag.constraint_name
            == "ck_role_request_emails_single_source"
        )

        assert RoleRequestEmail.query.count() == 0


def test_email_constraint_rejects_multiple_sources(
    app,
    client,
    comment_location,
):
    request_id = create_pending_request(client, app)

    with app.app_context():
        comment = Comment(
            user_id=1,
            location_id=comment_location,
            title="Test komentar",
            text="Testiranje ogranicenja baze.",
        )

        db.session.add(comment)
        db.session.commit()

        notification = RoleRequestEmail(
            role_request_id=request_id,
            comment_id=comment.id,
            recipient="test@example.com",
            subject="Test notification",
            body="Notification with multiple sources.",
        )

        db.session.add(notification)

        with pytest.raises(IntegrityError) as exc_info:
            db.session.commit()

        db.session.rollback()

        assert (
            exc_info.value.orig.diag.constraint_name
            == "ck_role_request_emails_single_source"
        )

        assert RoleRequestEmail.query.count() == 0


def test_email_constraint_rejects_duplicate_comment_notification(
    app,
    comment_location,
):
    with app.app_context():
        comment, notification = create_comment_notification(
            comment_location
        )

        comment_id = comment.id
        notification_id = notification.id

        duplicate = RoleRequestEmail(
            role_request_id=None,
            comment_id=comment_id,
            recipient="test@example.com",
            subject="Duplicate notification",
            body="Duplicate email for the same comment.",
        )

        db.session.add(duplicate)

        with pytest.raises(IntegrityError) as exc_info:
            db.session.commit()

        db.session.rollback()

        assert (
            exc_info.value.orig.diag.constraint_name
            == "uq_role_request_emails_comment_id"
        )

        remaining = RoleRequestEmail.query.filter_by(
            comment_id=comment_id,
        ).all()

        assert len(remaining) == 1
        assert remaining[0].id == notification_id