import logging

from flask import current_app

from .client import RedisError, get_redis

log = logging.getLogger(__name__)


def _norm(email: str) -> str:
    return email.strip().lower()


def _fail_key(email: str) -> str:
    return f"login_fail:{_norm(email)}"


def _block_key(email: str) -> str:
    return f"login_block:{_norm(email)}"


def _block_seconds() -> int:
    return int(current_app.config["LOGIN_BLOCK_MINUTES"]) * 60


def blocked_seconds(email: str) -> int:
    try:
        ttl = get_redis().ttl(_block_key(email))
    except RedisError:
        log.warning("Redis nije dostupan: provera blokade je preskočena", exc_info=True)
        raise
    return ttl if ttl > 0 else 0


def register_failure(email: str) -> int:
    block_for = _block_seconds()
    try:
        client = get_redis()
        pipe = client.pipeline()  # MULTI/EXEC: brojanje je atomično
        pipe.incr(_fail_key(email))
        pipe.expire(_fail_key(email), block_for)
        count = pipe.execute()[0]

        if count >= int(current_app.config["LOGIN_MAX_ATTEMPTS"]):
            pipe = client.pipeline()
            pipe.set(_block_key(email), "1", ex=block_for)
            pipe.delete(_fail_key(email))
            pipe.execute()
            return block_for
    except RedisError:
        log.warning("Redis nije dostupan: neuspešna prijava nije zabeležena", exc_info=True)
        raise
    return 0


def clear_failures(email: str) -> None:
    try:
        get_redis().delete(_fail_key(email))
    except RedisError:
        log.warning("Redis nije dostupan: brojač neuspeha nije obrisan", exc_info=True)
        raise
