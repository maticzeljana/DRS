from flask import Blueprint

from backend.api.schemas.auth import RegisterSchema
from backend.api.schemas.user import user_schema
from backend.api.utils import load_json
from backend.services import auth_service

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

register_schema = RegisterSchema()


@auth_bp.post("/register")
def register():
    data = load_json(register_schema)
    user = auth_service.register_user(data)
    return user_schema.dump(user), 201
