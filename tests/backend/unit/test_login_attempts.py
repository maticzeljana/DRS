import pytest
import redis

from backend.infra.redis import login_attempts


@pytest.fixture
def ctx(app):
    with app.app_context():
        yield


def fail(email="ana@example.com"):
    attempt = login_attempts.start_attempt(email)
    return attempt.blocked_for or login_attempts.register_failure(email, attempt.number)


def test_first_two_failures_do_not_block(ctx, fake_redis):
    assert fail() == 0
    assert fail() == 0
    assert login_attempts.blocked_seconds("ana@example.com") == 0
    assert fake_redis.get("login_fail:ana@example.com") == "2"
    assert not fake_redis.exists("login_block:ana@example.com")


def test_failure_counter_has_a_ttl(ctx, fake_redis):
    fail()
    assert 0 < fake_redis.ttl("login_fail:ana@example.com") <= 900


def test_third_failure_blocks_for_15_minutes_and_resets_counter(ctx, fake_redis):
    fail()
    fail()
    assert fail() == 900

    assert fake_redis.get("login_block:ana@example.com") == "1"
    assert 890 < fake_redis.ttl("login_block:ana@example.com") <= 900
    assert not fake_redis.exists("login_fail:ana@example.com")


def test_blocked_seconds_returns_remaining_time(ctx, fake_redis):
    for _ in range(3):
        fail()
    assert 890 < login_attempts.blocked_seconds("ana@example.com") <= 900


def test_clear_failures_resets_the_counter(ctx, fake_redis):
    fail()
    fail()
    login_attempts.clear_failures("ana@example.com")
    assert not fake_redis.exists("login_fail:ana@example.com")
    assert fail() == 0
    assert fake_redis.get("login_fail:ana@example.com") == "1"


def test_emails_are_independent(ctx):
    for _ in range(3):
        fail("ana@example.com")
    assert login_attempts.blocked_seconds("ana@example.com") > 0
    assert login_attempts.blocked_seconds("pera@example.com") == 0
    assert fail("pera@example.com") == 0


def test_email_case_and_spaces_share_one_counter(ctx, fake_redis):
    fail("Ana@Example.COM")
    fail("  ana@example.com ")
    assert fake_redis.get("login_fail:ana@example.com") == "2"


def test_limits_are_configurable(ctx, app, monkeypatch):
    monkeypatch.setitem(app.config, "LOGIN_MAX_ATTEMPTS", 2)
    monkeypatch.setitem(app.config, "LOGIN_BLOCK_MINUTES", 5)
    assert fail() == 0
    assert fail() == 300


class BrokenRedis:
    def __getattr__(self, name):
        raise redis.ConnectionError("Redis ne radi")


def test_redis_outage_raises_for_auth_state(ctx, monkeypatch):
    monkeypatch.setattr(login_attempts, "get_redis", lambda: BrokenRedis())
    with pytest.raises(redis.RedisError):
        login_attempts.blocked_seconds("ana@example.com")
    with pytest.raises(redis.RedisError):
        fail()
    with pytest.raises(redis.RedisError):
        login_attempts.clear_failures("ana@example.com")
