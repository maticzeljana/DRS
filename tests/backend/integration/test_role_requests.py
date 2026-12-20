from datetime import date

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

from backend.infra.notifications.email import EmailSubmissionError
from sqlalchemy.exc import IntegrityError

URL = "/api/role-requests"
MY_URL = f"{URL}/me"


@pytest.fixture
def app():
    """Create an isolated application and database for each test."""

    app = Flask(__name__)

    app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
        JWT_SECRET_KEY="test-secret-test-secret-test-secret-12",
    )

    db.init_app(app)
    jwt.init_app(app)
    register_jwt_handlers(jwt)

    app.register_blueprint(api)

    with app.app_context():
        db.create_all()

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
        db.drop_all()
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


@pytest.fixture(autouse=True)
def email_sender(monkeypatch):
    """Prevent actual emails from being sent during tests."""

    sender = MagicMock(return_value="test-email-job-id")

    monkeypatch.setattr(
        role_request_service,
        "send_email",
        sender,
    )

    return sender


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

def test_admin_can_approve_request(client, app, email_sender):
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

    email_sender.assert_called_once()

    email = email_sender.call_args.kwargs

    assert email["to"] == "user1@example.com"
    assert email["subject"] == "Zahtev za ulogu autora je odobren"


def test_admin_can_reject_request(client, app, email_sender):
    request_id = create_pending_request(client, app)

    response = client.post(
        f"{ADMIN_URL}/{request_id}/reject",
        headers=headers(app, 3),
        json={"reject_reason": "  Nedovoljno iskustva.  "},
    )

    assert response.status_code == 200
    assert response.get_json()["status"] == "rejected"
    assert response.get_json()["reject_reason"] == "Nedovoljno iskustva."

    with app.app_context():
        request = db.session.get(RoleRequest, request_id)
        user = db.session.get(User, 1)

        assert request.status == "rejected"
        assert request.reject_reason == "Nedovoljno iskustva."
        assert user.role == "angler"

    email_sender.assert_called_once()

    email = email_sender.call_args.kwargs

    assert email["to"] == "user1@example.com"
    assert email["subject"] == "Zahtev za ulogu autora je odbijen"
    assert "Nedovoljno iskustva." in email["body"]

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
    email_sender,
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
    email_sender.assert_not_called()

@pytest.mark.parametrize("action", ["approve", "reject"])
def test_nonexistent_request_returns_404(
    client,
    app,
    email_sender,
    action,
):
    response = client.post(
        f"{ADMIN_URL}/999/{action}",
        headers=headers(app, 3),
        json={"reject_reason": "Test reason"},
    )

    assert response.status_code == 404
    email_sender.assert_not_called()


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
    email_sender,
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
    email_sender.assert_not_called()


@pytest.mark.parametrize("first_action", ["approve", "reject"])
@pytest.mark.parametrize("second_action", ["approve", "reject"])
def test_processed_request_cannot_be_processed_again(
    client,
    app,
    email_sender,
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

        if first_action == "approve":
            assert request.status == "approved"
            assert request.reject_reason is None
            assert user.role == "author"
        else:
            assert request.status == "rejected"
            assert request.reject_reason == "Original reason"
            assert user.role == "angler"

    email_sender.assert_called_once()

@pytest.mark.parametrize(
    "action, expected_status, expected_role",
    [
        ("approve", "approved", "author"),
        ("reject", "rejected", "angler"),
    ],
)
def test_email_failure_does_not_undo_decision(
    client,
    app,
    email_sender,
    action,
    expected_status,
    expected_role,
):
    request_id = create_pending_request(client, app)

    email_sender.side_effect = EmailSubmissionError(
        "Simulated email failure"
    )

    response = client.post(
        f"{ADMIN_URL}/{request_id}/{action}",
        headers=headers(app, 3),
        json={"reject_reason": "Test rejection reason"},
    )

    assert response.status_code == 200

    with app.app_context():
        request = db.session.get(RoleRequest, request_id)
        user = db.session.get(User, 1)

        assert request.status == expected_status
        assert user.role == expected_role

    email_sender.assert_called_once()

@pytest.mark.parametrize("action", ["approve", "reject"])
def test_failed_admin_commit_rolls_back(
    client,
    app,
    monkeypatch,
    email_sender,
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
                        admin_id=3,
                        request_id=request_id,
                    )
                else:
                    role_request_service.reject_request(
                        admin_id=3,
                        request_id=request_id,
                        reject_reason="Test reason",
                    )

        request = db.session.get(RoleRequest, request_id)
        user = db.session.get(User, 1)

        assert request.status == "pending"
        assert request.reject_reason is None
        assert user.role == "angler"

    email_sender.assert_not_called()

@pytest.mark.parametrize("action", ["approve", "reject"])
def test_failed_admin_commit_rolls_back(
    client,
    app,
    monkeypatch,
    email_sender,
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
                        admin_id=3,
                        request_id=request_id,
                    )
                else:
                    role_request_service.reject_request(
                        admin_id=3,
                        request_id=request_id,
                        reject_reason="Test reason",
                    )

        request = db.session.get(RoleRequest, request_id)
        user = db.session.get(User, 1)

        assert request.status == "pending"
        assert request.reject_reason is None
        assert user.role == "angler"

    email_sender.assert_not_called()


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