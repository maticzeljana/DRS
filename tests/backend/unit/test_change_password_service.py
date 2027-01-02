import time
from datetime import date
from unittest.mock import MagicMock

import pytest
from flask_jwt_extended import decode_token

from backend.domain import (
    InvalidFieldError,
    ServiceUnavailableError,
    TooManyRequestsError,
)
from backend.infra.persistence.models import User
from backend.infra.redis import RedisError, token_blocklist
from backend.infra.security.passwords import hash_password, verify_password
from backend.services import user_service

OLD, NEW = "Staralozinka1", "Novalozinka2"
JTI = "stari-jti"
TOKEN_LIFETIME = 3600  # trajanje starog tokena u sekundama; istek se računa u trenutku poziva


@pytest.fixture
def user():
    u = User(
        first_name="Ana", last_name="Anić", email="ana@example.com", password_hash=hash_password(OLD),
        birth_date=date(2000, 1, 1), gender="female", country="Srbija", street="Ulica",
        street_number="1", role="angler",
    )
    u.id = 7
    return u


@pytest.fixture(autouse=True)
def ctx(app, monkeypatch):
    monkeypatch.setattr(user_service, "db", MagicMock())
    with app.app_context():
        yield


def change(user, current=OLD, new=NEW):
    return user_service.change_password(user, current, new, JTI, time.time() + TOKEN_LIFETIME)


def test_password_is_replaced_by_a_new_hash(user):
    change(user)
    assert verify_password(user.password_hash, NEW)
    assert not verify_password(user.password_hash, OLD)
    assert user.password_hash != NEW


def test_changes_are_committed(user):
    change(user)
    user_service.db.session.commit.assert_called_once()


def test_returns_a_new_token_for_the_same_user(user):
    token = change(user)
    claims = decode_token(token)
    assert claims["sub"] == "7"
    assert claims["jti"] != JTI


def test_old_token_goes_on_the_blocklist_until_it_expires(user, fake_redis):
    change(user)
    assert token_blocklist.is_revoked(JTI)
    # Tolerancija od 30 s da test ne zavisi od brzine računara.
    assert TOKEN_LIFETIME - 30 < fake_redis.ttl(f"jwt_blacklist:{JTI}") <= TOKEN_LIFETIME


def test_wrong_current_password_is_a_400_style_error_not_a_401(user):
    with pytest.raises(InvalidFieldError) as exc:
        change(user, current="pogresna1")
    assert exc.value.field == "current_password"


def test_wrong_current_password_changes_nothing(user, fake_redis):
    with pytest.raises(InvalidFieldError):
        change(user, current="pogresna1")

    assert verify_password(user.password_hash, OLD)
    user_service.db.session.commit.assert_not_called()
    assert not token_blocklist.is_revoked(JTI)


def test_wrong_current_password_counts_as_a_failed_login(user, fake_redis):
    with pytest.raises(InvalidFieldError):
        change(user, current="pogresna1")
    assert fake_redis.get("login_fail:ana@example.com") == "1"


def test_third_wrong_attempt_blocks_for_15_minutes(user, fake_redis):
    for _ in range(2):
        with pytest.raises(InvalidFieldError):
            change(user, current="pogresna1")
    with pytest.raises(TooManyRequestsError) as exc:
        change(user, current="pogresna1")

    assert exc.value.retry_after == 900
    assert "15 min" in exc.value.message
    assert fake_redis.ttl("login_block:ana@example.com") > 0


def test_correct_current_password_is_rejected_while_blocked(user):
    for _ in range(3):
        with pytest.raises((InvalidFieldError, TooManyRequestsError)):
            change(user, current="pogresna1")
    with pytest.raises(TooManyRequestsError):
        change(user)
    assert verify_password(user.password_hash, OLD)


def test_success_clears_the_failure_counter(user, fake_redis):
    with pytest.raises(InvalidFieldError):
        change(user, current="pogresna1")
    change(user)
    assert not fake_redis.exists("login_fail:ana@example.com")


def test_new_password_must_differ_from_the_current_one(user, fake_redis):
    with pytest.raises(InvalidFieldError) as exc:
        change(user, current=OLD, new=OLD)

    assert exc.value.field == "new_password"
    assert verify_password(user.password_hash, OLD)
    assert not fake_redis.exists("login_fail:ana@example.com")  # nije neuspela prijava


def test_redis_outage_on_revoke_stops_the_change(user, monkeypatch):
    def boom(jti, exp):
        raise RedisError("Redis ne radi")

    monkeypatch.setattr(token_blocklist, "revoke", boom)
    with pytest.raises(ServiceUnavailableError):
        change(user)

    assert verify_password(user.password_hash, OLD)
    assert user_service.db.session.commit.call_count == 0


def test_redis_outage_on_counter_reset_leaves_password_and_token(user, monkeypatch, fake_redis):
    def boom(email):
        raise RedisError("Redis ne radi")

    monkeypatch.setattr(user_service.login_attempts, "clear_failures", boom)
    with pytest.raises(ServiceUnavailableError):
        change(user)

    assert verify_password(user.password_hash, OLD)
    user_service.db.session.commit.assert_not_called()
    assert not token_blocklist.is_revoked(JTI)

