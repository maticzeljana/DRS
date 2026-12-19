import redis
from flask import current_app
from redis.exceptions import RedisError

__all__ = ["RedisError", "get_redis", "reset_redis", "set_redis"]

_EXTENSION_KEY = "fishing_redis"
_override: redis.Redis | None = None


def get_redis() -> redis.Redis:
    if _override is not None:
        return _override
    client = current_app.extensions.get(_EXTENSION_KEY)
    if client is None:
        client = redis.Redis.from_url(
            current_app.config["REDIS_URL"],
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
        current_app.extensions[_EXTENSION_KEY] = client
    return client


def set_redis(client: redis.Redis) -> None:
    global _override
    _override = client


def reset_redis() -> None:
    global _override
    _override = None
