"""PRIVREMENA verzija zaštite ruta. Željana je kasnije zamenjuje pravom (JWT),
sa istim imenima: login_required, role_required(role) i g.user.

Dok ne postoji prava prijava, svaki zahtev se tretira kao da ga šalje test autor.
Za probu tuđeg naloga u zahtev dodaj zaglavlje X-Test-User: angler@fishing.local
"""
from functools import wraps

from flask import g, request

from backend.infra.persistence.models import User


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        email = request.headers.get("X-Test-User", "author@fishing.local")
        user = User.query.filter_by(email=email).first()
        if user is None:
            return {"error": "Test korisnik ne postoji (pokreni seed)."}, 401
        g.user = user
        return fn(*args, **kwargs)

    return wrapper


def role_required(role):
    def decorator(fn):
        @login_required
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not g.user.has_role(role):
                return {"error": "Nemate dozvolu za ovu akciju."}, 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator