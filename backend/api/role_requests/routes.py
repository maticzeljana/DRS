from flask import Blueprint, jsonify

from backend.api.role_requests.schemas import role_request_schema
from backend.infra.security.auth import current_user, login_required
from backend.services import role_request_service


role_requests_bp = Blueprint(
    "role_requests",
    __name__,
    url_prefix="/role-requests",
)


@role_requests_bp.post("")
@login_required
def submit_request():
    role_request = role_request_service.submit_request(
        current_user().id
    )

    return role_request_schema.dump(role_request), 201


@role_requests_bp.get("/me")
@login_required
def get_my_request():
    role_request = role_request_service.get_latest_request(
        current_user().id
    )

    if role_request is None:
        return jsonify(None), 200

    return role_request_schema.dump(role_request), 200