"""Business logic for author role requests."""

from backend.bootstrap.extensions import db
from backend.domain import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    UserRole,
)
from backend.domain.role_request_status import RoleRequestStatus
from backend.infra.persistence.models import User
from backend.infra.persistence.models.role_request import RoleRequest


def submit_request(user_id: int) -> RoleRequest:
    """Submit a request to become an author."""

    try:
        user = (
        User.query
        .filter_by(id=user_id)
        .populate_existing()
        .with_for_update()
        .first()
    )

        if user is None:
            raise NotFoundError(
                "Korisnik nije pronađen."
            )

        if not user.has_role(UserRole.ANGLER):
            raise PermissionDeniedError(
                "Samo ribolovac može podneti zahtev za ulogu autora."
            )

        existing_request = RoleRequest.query.filter_by(
            user_id=user_id,
            status=RoleRequestStatus.PENDING.value,
        ).first()

        if existing_request is not None:
            raise ConflictError(
                "Već imate zahtev koji čeka obradu."
            )

        role_request = RoleRequest(
            user_id=user_id,
            status=RoleRequestStatus.PENDING.value,
        )

        db.session.add(role_request)
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return role_request


def get_latest_request(user_id: int) -> RoleRequest | None:
    """Return the user's most recent role request."""

    return (
        RoleRequest.query
        .filter_by(user_id=user_id)
        .order_by(
            RoleRequest.created_at.desc(),
            RoleRequest.id.desc(),
        )
        .first()
    )