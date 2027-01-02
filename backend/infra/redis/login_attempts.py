import logging
from typing import NamedTuple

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


class Attempt(NamedTuple):
    blocked_for: int  # 0 znači da lozinka sme da se proveri
    number: int       # redni broj pokušaja u tekućem prozoru


def start_attempt(email: str) -> Attempt:
    """Računa pokušaj PRE provere lozinke, da paralelni zahtevi ne zaobiđu limit.

    Provera blokade i brojanje su u istoj MULTI/EXEC transakciji, pa svaki zahtev
    dobija svoj redni broj i najviše LOGIN_MAX_ATTEMPTS stiže do provere lozinke.
    """
    block_for = _block_seconds()
    try:
        client = get_redis()
        pipe = client.pipeline()
        pipe.ttl(_block_key(email))
        pipe.incr(_fail_key(email))
        pipe.expire(_fail_key(email), block_for)
        ttl, number, _ = pipe.execute()

        if ttl > 0:
            # Već blokiran: brojač se ne prenosi u vreme posle blokade.
            client.delete(_fail_key(email))
            return Attempt(ttl, number)
    except RedisError:
        log.warning("Redis nije dostupan: pokušaj prijave nije zabeležen", exc_info=True)
        raise
    if number > int(current_app.config["LOGIN_MAX_ATTEMPTS"]):
        return Attempt(block_for, number)
    return Attempt(0, number)


def register_failure(email: str, number: int) -> int:
    """Posle pogrešne lozinke: ako je to bio poslednji dozvoljeni pokušaj, uvodi blokadu."""
    if number < int(current_app.config["LOGIN_MAX_ATTEMPTS"]):
        return 0
    block_for = _block_seconds()
    try:
        pipe = get_redis().pipeline()
        pipe.set(_block_key(email), "1", ex=block_for)
        pipe.delete(_fail_key(email))
        pipe.execute()
    except RedisError:
        log.warning("Redis nije dostupan: blokada prijave nije upisana", exc_info=True)
        raise
    return block_for


def clear_failures(email: str) -> None:
    try:
        get_redis().delete(_fail_key(email))
    except RedisError:
        log.warning("Redis nije dostupan: brojač neuspeha nije obrisan", exc_info=True)
        raise
