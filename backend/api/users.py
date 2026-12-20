from flask import Blueprint, request
from flask_jwt_extended import get_jwt

from backend.api.schemas.auth import ChangePasswordSchema
from backend.api.schemas.profile import ProfileSchema
from backend.api.schemas.user import user_schema
from backend.api.utils import load_json
from backend.infra.security.auth import current_user, login_required
from backend.services import user_service

users_bp = Blueprint("users", __name__, url_prefix="/users")

profile_schema = ProfileSchema()
password_schema = ChangePasswordSchema()


@users_bp.get("/me")
@login_required
def me():
    return user_schema.dump(current_user())


@users_bp.put("/me")
@login_required
def update_me():
    data = load_json(profile_schema)
    return user_schema.dump(user_service.update_profile(current_user(), data))


@users_bp.put("/me/image")
@login_required
def upload_my_image():
    user = user_service.set_profile_image(current_user(), request.files.get("image"))
    return user_schema.dump(user)


@users_bp.delete("/me/image")
@login_required
def remove_my_image():
    return user_schema.dump(user_service.remove_profile_image(current_user()))


@users_bp.put("/me/password")
@login_required
def change_my_password():
    data = load_json(password_schema)
    claims = get_jwt()
    token = user_service.change_password(
        current_user(), data["current_password"], data["new_password"], claims["jti"], claims["exp"]
    )
    return {"message": "Lozinka je promenjena.", "access_token": token, "token_type": "Bearer"}
