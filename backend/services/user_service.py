import logging
import math

from sqlalchemy.exc import IntegrityError

from backend.bootstrap.extensions import db
from backend.domain import (
    ConflictError,
    InvalidFieldError,
    ServiceUnavailableError,
    TooManyRequestsError,
)
from backend.infra.media import save_image
from backend.infra.persistence.models import User
from backend.infra.redis import RedisError, login_attempts, token_blocklist
from backend.infra.security.passwords import hash_password, verify_password
from backend.infra.security.tokens import issue_access_token
from backend.services.author_ranking_service import invalidate_rankings

log = logging.getLogger(__name__)

EMAIL_TAKEN = "Korisnik sa ovim imejlom već postoji."

PROFILE_FIELDS = (
    "first_name", "last_name", "email", "birth_date", "gender", "country", "street", "street_number",
)


def _email_taken_by_other(email: str, user_id: int) -> bool:
    return User.query.filter(User.email == email, User.id != user_id).first() is not None


def update_profile(user: User, data: dict) -> User:
    if _email_taken_by_other(data["email"], user.id):
        raise ConflictError(EMAIL_TAKEN)

    for field in PROFILE_FIELDS:
        setattr(user, field, data[field])
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ConflictError(EMAIL_TAKEN)
    # Ime autora se prikazuje u top listama.
    invalidate_rankings()
    return user


def set_profile_image(user: User, file) -> User:
    user.image_url = save_image(file, "profiles")
    db.session.commit()
    return user


def remove_profile_image(user: User) -> User:
    user.image_url = None
    db.session.commit()
    return user


def _blocked_error(seconds: int) -> TooManyRequestsError:
    minutes = math.ceil(seconds / 60)
    return TooManyRequestsError(
        f"Previše neuspešnih pokušaja. Pokušajte ponovo za {minutes} min.", seconds
    )


def change_password(user: User, current_password: str, new_password: str, jti: str, expires_at: float) -> str:
    try:
        attempt = login_attempts.start_attempt(user.email)
    except RedisError as exc:
        raise ServiceUnavailableError(
            "Promena lozinke trenutno nije dostupna jer stanje prijava nije dostupno."
        ) from exc
    if attempt.blocked_for:
        raise _blocked_error(attempt.blocked_for)

    if not verify_password(user.password_hash, current_password):
        try:
            blocked_for = login_attempts.register_failure(user.email, attempt.number)
        except RedisError as exc:
            raise ServiceUnavailableError(
                "Promena lozinke trenutno nije dostupna jer stanje prijava nije dostupno."
            ) from exc
        if blocked_for:
            raise _blocked_error(blocked_for)
        raise InvalidFieldError("current_password", "Trenutna lozinka nije ispravna.")

    try:
        login_attempts.clear_failures(user.email)
    except RedisError as exc:
        raise ServiceUnavailableError(
            "Promena lozinke trenutno nije dostupna jer stanje prijava nije dostupno."
        ) from exc

    if current_password == new_password:
        raise InvalidFieldError("new_password", "Nova lozinka mora biti različita od trenutne.")

    try:
        token_blocklist.revoke(jti, expires_at)
    except RedisError as exc:
        raise ServiceUnavailableError(
            "Promena lozinke trenutno nije dostupna jer crna lista tokena nije dostupna."
        ) from exc

    user.password_hash = hash_password(new_password)
    db.session.commit()
    return issue_access_token(user.id)
