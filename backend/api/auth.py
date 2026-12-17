from flask import Blueprint

from backend.api.schemas.auth import LoginSchema, RegisterSchema
from backend.api.schemas.user import user_schema
from backend.api.utils import load_json
from backend.services import auth_service

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

register_schema = RegisterSchema()
login_schema = LoginSchema()


@auth_bp.post("/register")
def register():
    data = load_json(register_schema)
    user = auth_service.register_user(data)
    return user_schema.dump(user), 201


@auth_bp.post("/login")
def login():
    data = load_json(login_schema)
    user, token = auth_service.login_user(data["email"], data["password"])
    return {"access_token": token, "token_type": "Bearer", "user": user_schema.dump(user)}
