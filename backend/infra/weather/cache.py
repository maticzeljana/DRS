"""Keš prognoze u Redis-u, po koordinatama (sopstvena implementacija).

Dva nivoa za iste koordinate:
- SVEŽ (kratak TTL, npr. 15 min): dok postoji, API se uopšte ne poziva.
- POSLEDNJI USPEŠAN (dug TTL, npr. 7 dana): koristi se samo kada API ne radi,
  da korisnik vidi bar poslednju poznatu prognozu (označenu kao zastarelu).

Koordinate se zaokružuju na 2 decimale (oko 1 km), pa bliske lokacije dele keš.
Ako Redis nije dostupan, keš se preskače: prognoza se tada uzima direktno sa API-ja.
"""
import json
import logging

from backend.infra.redis import RedisError, get_redis

log = logging.getLogger(__name__)


def coords_key(latitude: float, longitude: float) -> str:
    return f"{latitude:.2f}:{longitude:.2f}"


def _fresh(key: str) -> str:
    return f"weather:fresh:{key}"


def _last(key: str) -> str:
    return f"weather:last:{key}"


def _get(redis_key: str) -> dict | None:
    try:
        raw = get_redis().get(redis_key)
    except RedisError:
        log.warning("Redis nije dostupan: keš prognoze se preskače.")
        return None
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return None  # pokvaren zapis tretiramo kao da ga nema


def get_fresh(key: str) -> dict | None:
    return _get(_fresh(key))


def get_last_good(key: str) -> dict | None:
    return _get(_last(key))


def store(key: str, forecast: dict, *, fresh_ttl: int, last_good_ttl: int) -> None:
    """Upisuje istu prognozu u oba nivoa, svaki sa svojim TTL-om."""
    payload = json.dumps(forecast, ensure_ascii=False)
    try:
        pipe = get_redis().pipeline()
        pipe.set(_fresh(key), payload, ex=fresh_ttl)
        pipe.set(_last(key), payload, ex=last_good_ttl)
        pipe.execute()
    except RedisError:
        log.warning("Redis nije dostupan: prognoza nije keširana.")
