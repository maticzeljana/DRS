import time

import pytest
import redis

from backend.infra.redis import token_blocklist


def test_revoked_token_is_reported_as_revoked(fake_redis):
    token_blocklist.revoke("abc-123", time.time() + 600)
    assert token_blocklist.is_revoked("abc-123") is True


def test_other_tokens_are_not_affected():
    token_blocklist.revoke("abc-123", time.time() + 600)
    assert token_blocklist.is_revoked("neki-drugi-jti") is False


def test_key_lives_until_the_token_would_expire(fake_redis):
    token_blocklist.revoke("abc-123", time.time() + 600)
    assert fake_redis.get("jwt_blacklist:abc-123") == "1"
    assert 595 <= fake_redis.ttl("jwt_blacklist:abc-123") <= 600


def test_already_expired_token_is_not_stored(fake_redis):
    token_blocklist.revoke("stari", time.time() - 5)
    assert not fake_redis.exists("jwt_blacklist:stari")


class BrokenRedis:
    def __getattr__(self, name):
        raise redis.ConnectionError("Redis ne radi")


def test_check_fails_open_when_redis_is_down(monkeypatch):
    monkeypatch.setattr(token_blocklist, "get_redis", lambda: BrokenRedis())
    assert token_blocklist.is_revoked("abc-123") is False


def test_check_raises_when_fail_close_is_requested(monkeypatch):
    monkeypatch.setattr(token_blocklist, "get_redis", lambda: BrokenRedis())
    with pytest.raises(redis.RedisError):
        token_blocklist.is_revoked("abc-123", raise_on_error=True)


def test_revoke_raises_when_redis_is_down(monkeypatch):
    # Odjava ne sme da prođe tiho, a da token ostane važeći.
    monkeypatch.setattr(token_blocklist, "get_redis", lambda: BrokenRedis())
    with pytest.raises(redis.RedisError):
        token_blocklist.revoke("abc-123", time.time() + 600)
