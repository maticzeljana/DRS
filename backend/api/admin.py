from io import BytesIO

from flask import Blueprint, send_file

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

from backend.api.schemas.admin_user import admin_users_schema
from backend.services import admin_user_service, report_service, statistics_service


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


@admin_bp.get("/users")
@role_required(UserRole.ADMIN)
def list_users():
    return admin_users_schema.dump(admin_user_service.list_users()), 200


@admin_bp.delete("/users/<int:user_id>")
@role_required(UserRole.ADMIN)
def delete_user(user_id: int):
    admin_user_service.delete_user(current_user().id, user_id)
    return "", 204


@admin_bp.get("/statistics")
@role_required(UserRole.ADMIN)
def statistics():
    return statistics_service.get_statistics(), 200


@admin_bp.get("/report")
@role_required(UserRole.ADMIN)
def download_report():
    response = send_file(
        BytesIO(report_service.build_report()),
        mimetype="application/pdf",
        as_attachment=True,
        download_name="izvestaj.pdf",
    )
    response.headers["Cache-Control"] = "no-store"
    return response
