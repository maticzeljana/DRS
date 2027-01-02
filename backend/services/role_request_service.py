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
from sqlalchemy import select
from backend.domain import (
    ConflictError,
    DomainError,
    NotFoundError,
    PermissionDeniedError,
    UserRole,
)
import logging
from sqlalchemy.exc import IntegrityError

from backend.infra.persistence.models.role_request_email import (
    RoleRequestEmail,
)
from backend.infra.websocket import emit_to_admins, emit_to_user
from backend.services.ids import is_db_id
from backend.bootstrap.extensions import db


logger = logging.getLogger(__name__)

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

    except IntegrityError as exc:
        db.session.rollback()

        constraint_name = getattr(
            getattr(exc.orig, "diag", None),
            "constraint_name",
            None,
        )

        if constraint_name == "uq_role_requests_pending_user_id":
            raise ConflictError(
                "Već imate zahtev koji čeka obradu."
            ) from exc

        raise

    except Exception:
        db.session.rollback()
        raise

    # The request is already committed. A socket failure must not trigger a retry.
    try:
        emit_to_admins("role_request:new", {"id": role_request.id})
    except Exception:
        logger.exception("Failed to notify admins of a new role request")
    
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

def _require_admin(admin_id: int) -> User:
    """Verify that the user has administrator privileges."""

    admin = db.session.get(
        User,
        admin_id,
        populate_existing=True,
    )

    if admin is None:
        raise NotFoundError("Korisnik nije pronađen.")

    if not admin.has_role(UserRole.ADMIN):
        raise PermissionDeniedError(
            "Samo administrator može upravljati zahtevima."
        )

    return admin


def list_pending_requests(admin_id: int) -> list[dict]:
    """Return all pending author role requests."""

    _require_admin(admin_id)

    statement = (
        select(
            RoleRequest.id,
            RoleRequest.user_id,
            RoleRequest.status,
            RoleRequest.reject_reason,
            RoleRequest.created_at,
            User.first_name,
            User.last_name,
            User.email,
        )
        .join(User, User.id == RoleRequest.user_id)
        .where(
            RoleRequest.status == RoleRequestStatus.PENDING.value
        )
        .order_by(
            RoleRequest.created_at.asc(),
            RoleRequest.id.asc(),
        )
    )

    rows = db.session.execute(statement).mappings().all()

    return [dict(row) for row in rows]

def _lock_request_for_decision(
    request_id: int,
) -> tuple[RoleRequest, User]:
    """Lock the user and role request for an admin decision."""
    if not is_db_id(request_id):
        raise NotFoundError("Zahtev nije pronađen.")

    user_id = db.session.execute(
        select(RoleRequest.user_id).where(
            RoleRequest.id == request_id
        )
    ).scalar_one_or_none()

    if user_id is None:
        raise NotFoundError("Zahtev nije pronađen.")

    user = (
        User.query
        .filter_by(id=user_id)
        .populate_existing()
        .with_for_update()
        .first()
    )

    if user is None:
        raise NotFoundError("Korisnik nije pronađen.")

    role_request = (
        RoleRequest.query
        .filter_by(id=request_id, user_id=user_id)
        .populate_existing()
        .with_for_update()
        .first()
    )

    if role_request is None:
        raise NotFoundError("Zahtev nije pronađen.")

    if role_request.status != RoleRequestStatus.PENDING.value:
        raise ConflictError("Zahtev je već obrađen.")

    return role_request, user

def _notify_role_request_decision(
    user_id: int,
    request_id: int,
) -> None:
    try:
        emit_to_user(
            user_id,
            "role_request:decided",
            {"id": request_id},
        )
    except Exception:
        logger.exception(
            "Failed to notify user %s of role request decision",
            user_id,
        )



def approve_request(
    admin_id: int,
    request_id: int,
) -> RoleRequest:
    """Approve a role request and promote the user to author."""

    try:
        _require_admin(admin_id)

        role_request, user = _lock_request_for_decision(
            request_id
        )

        if not user.has_role(UserRole.ANGLER):
            raise ConflictError(
                "Korisnik više nema ulogu ribolovca."
            )

        role_request.status = RoleRequestStatus.APPROVED.value
        role_request.reject_reason = None

        user.role = UserRole.AUTHOR.value

        _queue_decision_email(
            request_id=role_request.id,
            recipient=user.email,
            subject="Zahtev za ulogu autora je odobren",
            body=(
                "Poštovani,\n\n"
                "Vaš zahtev za ulogu autora je odobren.\n"
                "Sada možete dodavati i upravljati svojim "
                "ribolovnim lokacijama.\n\n"
                "Srdačan pozdrav,\n"
                "DRS tim"
            ),
        )
        user_id = user.id
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    _notify_role_request_decision(user_id, request_id)

    return role_request

def reject_request(
    admin_id: int,
    request_id: int,
    reject_reason: str,
) -> RoleRequest:
    """Reject a pending role request with a mandatory reason."""

    try:
        _require_admin(admin_id)

        if not isinstance(reject_reason, str):
            raise DomainError("Razlog odbijanja je obavezan.")

        reason = reject_reason.strip()

        if not reason:
            raise DomainError("Razlog odbijanja je obavezan.")

        if len(reason) > 2000:
            raise DomainError(
                "Razlog odbijanja ne sme imati više od 2000 karaktera."
            )

        role_request, user = _lock_request_for_decision(
            request_id
        )

        role_request.status = RoleRequestStatus.REJECTED.value
        role_request.reject_reason = reason

        _queue_decision_email(
            request_id=role_request.id,
            recipient=user.email,
            subject="Zahtev za ulogu autora je odbijen",
            body=(
                "Poštovani,\n\n"
                "Vaš zahtev za ulogu autora je odbijen.\n\n"
                f"Razlog odbijanja: {reason}\n\n"
                "Možete podneti novi zahtev putem aplikacije.\n\n"
                "Srdačan pozdrav,\n"
                "DRS tim"
            ),
        )

        user_id = user.id
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    _notify_role_request_decision(user_id, request_id)

    return role_request

def _queue_decision_email(
    request_id: int,
    recipient: str,
    subject: str,
    body: str,
) -> None:
    """Store an email notification in the current transaction."""

    notification = RoleRequestEmail(
        role_request_id=request_id,
        recipient=recipient,
        subject=subject,
        body=body,
        status="pending",
        attempts=0,
    )

    db.session.add(notification)