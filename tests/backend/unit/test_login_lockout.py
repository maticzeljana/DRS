"""Blokada prijave posle tri neuspeha i odjava, na nivou servisa (bez HTTP-a i baze)."""
import threading
import time
from datetime import date

import pytest
from flask import current_app
from flask_jwt_extended import decode_token

from backend.domain import AuthenticationError, ServiceUnavailableError, TooManyRequestsError
from backend.infra.persistence.models import User
from backend.infra.redis import RedisError, token_blocklist
from backend.infra.security.passwords import hash_password
from backend.services import auth_service

EMAIL = "ana@example.com"


@pytest.fixture
def user():
    u = User(
        first_name="Ana", last_name="Anić", email=EMAIL, password_hash=hash_password("Lozinka123"),
        birth_date=date(2000, 1, 1), gender="female", country="Srbija", street="Ulica",
        street_number="1", role="angler",
    )
    u.id = 7
    return u


@pytest.fixture(autouse=True)
def users_table(monkeypatch, user, app):
    monkeypatch.setattr(auth_service, "_find_user", lambda e: user if e == EMAIL else None)
    with app.app_context():
        yield


def wrong(email=EMAIL):
    return auth_service.login_user(email, "pogresna")


def test_first_two_failures_are_plain_401():
    for _ in range(2):
        with pytest.raises(AuthenticationError):
            wrong()


def test_third_failure_blocks_with_retry_after_15_minutes():
    for _ in range(2):
        with pytest.raises(AuthenticationError):
            wrong()
    with pytest.raises(TooManyRequestsError) as exc:
        wrong()

    assert exc.value.retry_after == 900
    assert "15 min" in exc.value.message


def test_correct_password_is_rejected_while_blocked():
    for _ in range(3):
        with pytest.raises((AuthenticationError, TooManyRequestsError)):
            wrong()
    with pytest.raises(TooManyRequestsError):
        auth_service.login_user(EMAIL, "Lozinka123")


def test_successful_login_resets_the_counter():
    for _ in range(2):
        with pytest.raises(AuthenticationError):
            wrong()
    auth_service.login_user(EMAIL, "Lozinka123")
    for _ in range(2):  # opet 2 neuspeha: brojač je krenuo od nule, nema blokade
        with pytest.raises(AuthenticationError):
            wrong()


def test_unknown_emails_are_counted_too_so_existence_is_not_revealed():
    for _ in range(2):
        with pytest.raises(AuthenticationError):
            wrong("nema@example.com")
    with pytest.raises(TooManyRequestsError):
        wrong("nema@example.com")


def test_other_accounts_are_not_blocked():
    for _ in range(3):
        with pytest.raises((AuthenticationError, TooManyRequestsError)):
            wrong("nema@example.com")
    user, token = auth_service.login_user(EMAIL, "Lozinka123")
    assert token


def test_login_works_again_when_the_block_expires(fake_redis):
    for _ in range(3):
        with pytest.raises((AuthenticationError, TooManyRequestsError)):
            wrong()
    fake_redis.delete(f"login_block:{EMAIL}")  # isto što TTL uradi posle 15 minuta
    assert auth_service.login_user(EMAIL, "Lozinka123")[1]


def test_remaining_time_is_rounded_up_to_whole_minutes(fake_redis):
    fake_redis.set(f"login_block:{EMAIL}", "1", ex=61)
    with pytest.raises(TooManyRequestsError) as exc:
        auth_service.login_user(EMAIL, "Lozinka123")
    assert "2 min" in exc.value.message
    assert exc.value.retry_after <= 61


def test_logout_puts_the_token_on_the_blocklist(fake_redis, app):
    _, token = auth_service.login_user(EMAIL, "Lozinka123")
    claims = decode_token(token)

    auth_service.logout(claims["jti"], claims["exp"])

    assert token_blocklist.is_revoked(claims["jti"])
    assert fake_redis.ttl(f"jwt_blacklist:{claims['jti']}") > 0


def test_logout_reports_503_when_redis_is_down(monkeypatch):
    def boom(jti, exp):
        raise RedisError("Redis ne radi")

    monkeypatch.setattr(token_blocklist, "revoke", boom)
    with pytest.raises(ServiceUnavailableError):
        auth_service.logout("jti", 9999999999)


def test_login_reports_503_when_block_check_redis_is_down(monkeypatch):
    def boom(email):
        raise RedisError("Redis ne radi")

    monkeypatch.setattr(auth_service.login_attempts, "start_attempt", boom)
    with pytest.raises(ServiceUnavailableError):
        auth_service.login_user(EMAIL, "Lozinka123")


def test_wrong_password_reports_503_when_failure_state_redis_is_down(monkeypatch):
    def boom(email, number):
        raise RedisError("Redis ne radi")

    monkeypatch.setattr(auth_service.login_attempts, "register_failure", boom)
    monkeypatch.setitem(current_app.config, "LOGIN_MAX_ATTEMPTS", 1)
    with pytest.raises(ServiceUnavailableError):
        auth_service.login_user(EMAIL, "pogresna")


def test_successful_login_reports_503_when_failure_counter_cannot_be_cleared(monkeypatch):
    def boom(email):
        raise RedisError("Redis ne radi")

    monkeypatch.setattr(auth_service.login_attempts, "clear_failures", boom)
    with pytest.raises(ServiceUnavailableError):
        auth_service.login_user(EMAIL, "Lozinka123")


def test_parallel_attempts_cannot_check_more_than_three_passwords(app, monkeypatch):
    checked = []

    def slow_verify(password_hash, password):
        checked.append(password)
        time.sleep(0.2)  # svi ostali stižu dok prva provera još traje
        return False

    monkeypatch.setattr(auth_service, "verify_password", slow_verify)
    start = threading.Barrier(30)
    results = []

    def run():
        with app.app_context():
            start.wait()
            try:
                wrong()
            except (AuthenticationError, TooManyRequestsError) as exc:
                results.append(type(exc))

    threads = [threading.Thread(target=run) for _ in range(30)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(checked) == 3
    assert results.count(AuthenticationError) == 2
    assert results.count(TooManyRequestsError) == 28
