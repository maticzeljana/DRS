import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier
from uuid import uuid4

import pytest
from flask import Flask
from sqlalchemy import delete, text

from backend.bootstrap.extensions import db
from backend.domain import ConflictError, UserRole
from backend.infra.persistence.models import User
from backend.infra.persistence.models.role_request import RoleRequest
from backend.services import role_request_service

from sqlalchemy.exc import IntegrityError

from backend.infra.persistence.models.role_request_email import (
    RoleRequestEmail,
)


POSTGRES_URL = os.getenv("DRS_TEST_POSTGRES_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Requires an explicitly configured PostgreSQL test database.",
)


@pytest.fixture
def postgres_app():
    app = Flask(__name__)

    app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI=POSTGRES_URL,
    )

    db.init_app(app)

    with app.app_context():
        assert db.engine.dialect.name == "postgresql"

    yield app

    with app.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def test_records(postgres_app):
    unique_id = uuid4().hex

    with postgres_app.app_context():

        def make_user(name, role):
            return User(
                first_name=name,
                last_name="ConcurrencyTest",
                email=f"{name}-{unique_id}@example.invalid",
                password_hash="test-password-hash",
                birth_date=date(2000, 1, 1),
                gender="female",
                country="Srbija",
                street="Test ulica",
                street_number="1",
                role=role.value,
            )

        admin1 = make_user("AdminOne", UserRole.ADMIN)
        admin2 = make_user("AdminTwo", UserRole.ADMIN)
        angler = make_user("Angler", UserRole.ANGLER)

        db.session.add_all([admin1, admin2, angler])
        db.session.flush()

        request = RoleRequest(
            user_id=angler.id,
            status="pending",
        )

        db.session.add(request)
        db.session.flush()

        admin1_id = admin1.id
        admin2_id = admin2.id
        angler_id = angler.id
        request_id = request.id

        db.session.commit()

    try:
        yield admin1_id, admin2_id, angler_id, request_id

    finally:
        with postgres_app.app_context():
            db.session.execute(
                delete(RoleRequest).where(
                    RoleRequest.user_id == angler_id
                )
            )

            db.session.execute(
                delete(User).where(
                    User.id.in_([
                        admin1_id,
                        admin2_id,
                        angler_id,
                    ])
                )
            )

            db.session.commit()


@pytest.mark.parametrize(
    "actions",
    [
        ("approve", "approve"),
        ("reject", "reject"),
        ("approve", "reject"),
    ],
)
def test_concurrent_admin_decisions(
    postgres_app,
    test_records,
    actions,
):
    admin1_id, admin2_id, angler_id, request_id = test_records

    barrier = Barrier(2, timeout=10)

    def process_decision(admin_id, action):
        with postgres_app.app_context():
            db.session.execute(
                text("SET LOCAL lock_timeout = '5s'")
            )

            barrier.wait()

            try:
                if action == "approve":
                    request = role_request_service.approve_request(
                        admin_id,
                        request_id,
                    )
                else:
                    request = role_request_service.reject_request(
                        admin_id,
                        request_id,
                        "Test rejection reason",
                    )

                return "success", request.status

            except ConflictError:
                return "conflict", None

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(
            process_decision,
            admin1_id,
            actions[0],
        )

        second = executor.submit(
            process_decision,
            admin2_id,
            actions[1],
        )

        results = [
            first.result(timeout=20),
            second.result(timeout=20),
        ]

    assert sorted(
        outcome for outcome, _status in results
    ) == ["conflict", "success"]

    winning_status = next(
        status
        for outcome, status in results
        if outcome == "success"
    )

    with postgres_app.app_context():
        request = db.session.get(RoleRequest, request_id)
        user = db.session.get(User, angler_id)

        assert request.status == winning_status

        if winning_status == "approved":
            assert user.role == "author"
            assert request.reject_reason is None

        elif winning_status == "rejected":
            assert user.role == "angler"
            assert request.reject_reason == "Test rejection reason"

        else:
            pytest.fail("Unexpected request status")

        # Exactly one notification must be queued.
        notifications = RoleRequestEmail.query.filter_by(
            role_request_id=request_id,
        ).all()

        assert len(notifications) == 1

        notification = notifications[0]

        assert notification.status == "pending"
        assert notification.attempts == 0
        assert notification.recipient == user.email
        assert notification.sent_at is None
        assert notification.last_error is None

        if winning_status == "approved":
            assert "odobren" in notification.subject.lower()
        else:
            assert "Test rejection reason" in notification.body


def test_postgres_prevents_duplicate_pending_requests(
    postgres_app,
    test_records,
):
    _, _, angler_id, _ = test_records

    with postgres_app.app_context():
        duplicate = RoleRequest(
            user_id=angler_id,
            status="pending",
        )

        assert RoleRequest.query.filter_by(
            user_id=angler_id,
            status="pending",
        ).count() == 1

        db.session.add(duplicate)

        with pytest.raises(IntegrityError) as exc:
            db.session.commit()

        db.session.rollback()

        assert exc.value.orig.diag.constraint_name == (
            "uq_role_requests_pending_user_id"
        )

        assert RoleRequest.query.filter_by(
            user_id=angler_id,
            status="pending",
        ).count() == 1


def test_postgres_allows_multiple_historical_requests(
    postgres_app,
    test_records,
):
    _, _, angler_id, _ = test_records

    with postgres_app.app_context():
        db.session.add_all([
            RoleRequest(
                user_id=angler_id,
                status="rejected",
                reject_reason="First rejection",
            ),
            RoleRequest(
                user_id=angler_id,
                status="rejected",
                reject_reason="Second rejection",
            ),
        ])

        db.session.commit()

        assert RoleRequest.query.filter_by(
            user_id=angler_id,
        ).count() == 3

        assert RoleRequest.query.filter_by(
            user_id=angler_id,
            status="pending",
        ).count() == 1


def test_delete_user_cascades_to_requests(postgres_app, test_records):
    from backend.services import admin_user_service

    admin_id, _, user_id, request_id = test_records
    with postgres_app.app_context():
        admin_user_service.delete_user(admin_id, user_id)
        assert db.session.get(User, user_id) is None
        assert db.session.get(RoleRequest, request_id) is None
        assert db.session.get(User, admin_id) is not None


def test_delete_user_cascades_to_requests(postgres_app, test_records):
    from backend.services import admin_user_service

    admin_id, _, user_id, request_id = test_records
    with postgres_app.app_context():
        admin_user_service.delete_user(admin_id, user_id)
        assert db.session.get(User, user_id) is None
        assert db.session.get(RoleRequest, request_id) is None
        assert db.session.get(User, admin_id) is not None