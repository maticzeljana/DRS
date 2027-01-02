import math
from functools import lru_cache

from sqlalchemy.exc import IntegrityError

from backend.bootstrap.extensions import db
from backend.domain import (
    AuthenticationError,
    ConflictError,
    ServiceUnavailableError,
    TooManyRequestsError,
    UserRole,
)
from backend.infra.persistence.models import User
from backend.infra.redis import RedisError
from backend.infra.redis import login_attempts, token_blocklist
from backend.infra.security.passwords import hash_password, verify_password
from backend.infra.security.tokens import issue_access_token
from backend.infra.websocket.service import disconnect_token

EMAIL_TAKEN = "Korisnik sa ovim imejlom već postoji."
INVALID_CREDENTIALS = "Pogrešan imejl ili lozinka."


def _email_exists(email: str) -> bool:
    return User.query.filter_by(email=email).first() is not None


def _find_user(email: str) -> User | None:
    return User.query.filter_by(email=email).first()


@lru_cache(maxsize=1)
def _dummy_hash() -> str:
    return hash_password("dummy-password-for-timing")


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


def _blocked_error(seconds: int) -> TooManyRequestsError:
    minutes = math.ceil(seconds / 60)
    return TooManyRequestsError(
        f"Previše neuspešnih pokušaja prijave. Pokušajte ponovo za {minutes} min.", seconds
    )


def login_user(email: str, password: str) -> tuple[User, str]:
    try:
        attempt = login_attempts.start_attempt(email)
    except RedisError as exc:
        raise ServiceUnavailableError(
            "Prijava trenutno nije dostupna jer stanje prijava nije dostupno."
        ) from exc
    if attempt.blocked_for:
        raise _blocked_error(attempt.blocked_for)

    user = _find_user(email)
    if user is None:
        verify_password(_dummy_hash(), password)
        valid = False
    else:
        valid = verify_password(user.password_hash, password)

    if not valid:
        try:
            blocked_for = login_attempts.register_failure(email, attempt.number)
        except RedisError as exc:
            raise ServiceUnavailableError(
                "Prijava trenutno nije dostupna jer stanje prijava nije dostupno."
            ) from exc
        if blocked_for:
            raise _blocked_error(blocked_for)
        raise AuthenticationError(INVALID_CREDENTIALS)

    try:
        login_attempts.clear_failures(email)
    except RedisError as exc:
        raise ServiceUnavailableError(
            "Prijava trenutno nije dostupna jer stanje prijava nije dostupno."
        ) from exc
    return user, issue_access_token(user.id)


def logout(jti: str, expires_at: float) -> None:
    try:
        token_blocklist.revoke(jti, expires_at)
    except RedisError:
        raise ServiceUnavailableError(
            "Odjava na serveru trenutno nije uspela. Token će važiti do isteka."
        )

    disconnect_token(jti)