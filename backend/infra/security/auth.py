"""Zaštita ruta.

    from backend.infra.security.auth import login_required, role_required, current_user

    @bp.get("/nesto")
    @login_required                       # važi samo za prijavljene
    def nesto(): ... current_user() ...   # korisnik iz baze (isto što i g.user)

    @bp.post("/admin-nesto")
    @role_required(UserRole.ADMIN)        # prijavljen + uloga iz BAZE (ne iz tokena)
    def admin_nesto(): ...

Rute koje koriste samo @jwt_required() i get_jwt_identity() i dalje rade. Greške
tokena (nema ga, neispravan, istekao) svuda se vraćaju kao {"error": "..."} sa 401,
vidi register_jwt_handlers.
"""
from functools import wraps

from flask import g
from flask_jwt_extended import get_current_user, verify_jwt_in_request
from backend.bootstrap.extensions import db
from backend.domain import (
    AuthenticationError,
    PermissionDeniedError,
    ServiceUnavailableError,
    UserRole,
)
from backend.infra.persistence.models import User
from backend.infra.redis import RedisError, token_blocklist

def _load_user() -> User:
    verify_jwt_in_request()
    return get_current_user()


def current_user() -> User:
    return g.user


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        g.user = _load_user()
        return fn(*args, **kwargs)

    return wrapper


def role_required(*roles: UserRole):
    if not roles:
        raise ValueError("role_required traži bar jednu ulogu")
    allowed = [UserRole(r) for r in roles]

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = _load_user()
            if not user.has_role(*allowed):
                raise PermissionDeniedError("Nemate dozvolu za ovu akciju.")
            g.user = user
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def register_jwt_handlers(manager) -> None:

    @manager.user_lookup_loader
    def lookup_user(_header, payload):
        try:
            user_id = int(payload["sub"])
        except (KeyError, TypeError, ValueError):
            raise AuthenticationError("Neispravan token.") from None

        if not 1 <= user_id <= 2_147_483_647:
            raise AuthenticationError("Neispravan token.")

        return db.session.get(User, user_id)

    @manager.user_lookup_error_loader
    def missing_user(_header, _payload):
        return {
            "error": "Korisnik više ne postoji. Prijavite se ponovo."
        }, 401
    
    @manager.unauthorized_loader
    def missing_token(_reason):
        return {"error": "Potrebna je prijava."}, 401

    @manager.invalid_token_loader
    def invalid_token(_reason):
        return {"error": "Neispravan token."}, 401

    @manager.expired_token_loader
    def expired_token(_header, _payload):
        return {"error": "Sesija je istekla. Prijavite se ponovo."}, 401

    @manager.token_in_blocklist_loader
    def token_is_revoked(_header, payload):
        try:
            return token_blocklist.is_revoked(
                payload["jti"],
                raise_on_error=True,
            )
        except RedisError as exc:
            raise ServiceUnavailableError(
                "Autentifikacija trenutno nije dostupna jer Redis nije dostupan."
            ) from exc

    @manager.revoked_token_loader
    def revoked_token(_header, _payload):
        return {"error": "Sesija je završena. Prijavite se ponovo."}, 401
