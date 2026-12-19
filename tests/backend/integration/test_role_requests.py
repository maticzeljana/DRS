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