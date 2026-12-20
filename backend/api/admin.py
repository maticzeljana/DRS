from flask import Blueprint

from backend.api.schemas.role_request import (
    admin_role_requests_schema,
    reject_role_request_schema,
    role_request_schema,
)
from backend.api.utils import load_json
from backend.domain import UserRole
from backend.infra.security.auth import current_user, role_required
from backend.services import role_request_service


admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/admin",
)


@admin_bp.get("/role-requests")
@role_required(UserRole.ADMIN)
def list_role_requests():
    requests = role_request_service.list_pending_requests(
        current_user().id
    )

    return admin_role_requests_schema.dump(requests), 200


@admin_bp.post("/role-requests/<int:request_id>/approve")
@role_required(UserRole.ADMIN)
def approve_role_request(request_id: int):
    role_request = role_request_service.approve_request(
        admin_id=current_user().id,
        request_id=request_id,
    )

    return role_request_schema.dump(role_request), 200


@admin_bp.post("/role-requests/<int:request_id>/reject")
@role_required(UserRole.ADMIN)
def reject_role_request(request_id: int):
    data = load_json(reject_role_request_schema)

    role_request = role_request_service.reject_request(
        admin_id=current_user().id,
        request_id=request_id,
        reject_reason=data["reject_reason"],
    )

    return role_request_schema.dump(role_request), 200