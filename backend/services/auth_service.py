from sqlalchemy.exc import IntegrityError

from backend.bootstrap.extensions import db
from backend.domain import ConflictError, UserRole
from backend.infra.persistence.models import User
from backend.infra.security.passwords import hash_password

EMAIL_TAKEN = "Korisnik sa ovim imejlom već postoji."


def _email_exists(email: str) -> bool:
    return User.query.filter_by(email=email).first() is not None


def register_user(data: dict) -> User:
    if _email_exists(data["email"]):
        raise ConflictError(EMAIL_TAKEN)

    user = User(
        first_name=data["first_name"],
        last_name=data["last_name"],
        email=data["email"],
        password_hash=hash_password(data["password"]),
        birth_date=data["birth_date"],
        gender=data["gender"],
        country=data["country"],
        street=data["street"],
        street_number=data["street_number"],
        role=UserRole.ANGLER,
    )
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ConflictError(EMAIL_TAKEN)
    return user
