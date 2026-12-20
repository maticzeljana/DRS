import logging
import time

from .client import RedisError, get_redis

log = logging.getLogger(__name__)


def _key(jti: str) -> str:
    return f"jwt_blacklist:{jti}"


def revoke(jti: str, expires_at: float) -> None:
    ttl = int(expires_at - time.time())
    if ttl <= 0:
        return  # već istekao
    get_redis().set(_key(jti), "1", ex=ttl)


def is_revoked(
    jti: str,
    *,
    raise_on_error: bool = False,
) -> bool:
    try:
        return bool(get_redis().exists(_key(jti)))

    except RedisError:
        if raise_on_error:
            raise

        log.warning(
            "Redis nije dostupan: crna lista tokena "
            "nije proverena",
            exc_info=True,
        )
        return False
