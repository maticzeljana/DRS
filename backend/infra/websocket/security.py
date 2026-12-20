from flask import current_app
from redis import Redis
from redis.exceptions import RedisError
from backend.infra.redis import token_blocklist



def is_token_blacklisted(jti: str) -> bool:
    """Proverava da li je JWT token opozvan."""

    if not current_app.config.get("REDIS_URL"):
        raise RedisError("REDIS_URL nije konfigurisan.")

    return token_blocklist.is_revoked(
        jti,
        raise_on_error=True,
    )