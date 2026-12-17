from flask import Blueprint

from backend.api.schemas.user import user_schema
from backend.infra.security.auth import current_user, login_required

users_bp = Blueprint("users", __name__, url_prefix="/users")


@users_bp.get("/me")
@login_required
def me():
    return user_schema.dump(current_user())
