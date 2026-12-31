from flask import Blueprint
from flask_jwt_extended import get_jwt, jwt_required

from backend.api.auth.schemas import LoginSchema, RegisterSchema
from backend.api.users.schemas import user_schema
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


@auth_bp.post("/logout")
@jwt_required()
def logout():
    claims = get_jwt()
    auth_service.logout(claims["jti"], claims["exp"])
    return {"message": "Uspešno ste se odjavili."}
