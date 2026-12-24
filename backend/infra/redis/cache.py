"""Keš u Redis-u: TTL, invalidacija i rad bez Redis-a.

Ključevi su oblika cache:{prostor}:v{verzija}:{ključ}. Invalidacija samo poveća
verziju prostora (INCR), pa se stari zapisi više ne čitaju i sami nestaju kada im
istekne TTL. Tako ni zahtev koji je počeo pre izmene ne može da upiše zastareo
podatak pod novu verziju.

Upotreba:
    data = get_or_load("popular", "limit=10", ttl, load_popular)
    invalidate("popular", "top_authors")   # posle commit-a u bazu
"""

import json
import logging
from collections.abc import Callable
from typing import Any

from .client import RedisError, get_redis

log = logging.getLogger(__name__)


def _version_key(namespace: str) -> str:
    return f"cache_version:{namespace}"


def get_or_load(namespace: str, key: str, ttl: int, loader: Callable[[], Any]) -> Any:
    """Vraća vrednost iz keša, a ako je nema, učitava je preko loader() i pamti.

    loader mora da vrati vrednost koja može u JSON (dict, list, str, broj, bool, None).
    """
    if ttl <= 0:
        raise ValueError("TTL mora biti pozitivan")

    full_key = None
    try:
        client = get_redis()
        version = client.get(_version_key(namespace)) or "0"
        full_key = f"cache:{namespace}:v{version}:{key}"
        cached = client.get(full_key)
        if cached is not None:
            return json.loads(cached)
    except RedisError:
        log.warning("Redis nije dostupan: čita se iz baze", exc_info=True)
        full_key = None
    except json.JSONDecodeError:
        log.warning("Neispravan zapis u kešu: %s", full_key)

    # Greške iz loader-a (npr. baza) namerno se ne hvataju.
    payload = json.dumps(loader())

    if full_key is not None:
        try:
            get_redis().set(full_key, payload, ex=ttl)
        except RedisError:
            log.warning("Redis nije dostupan: podatak nije keširan", exc_info=True)

    # Isti oblik i pri promašaju i pri pogotku (npr. tuple postaje list).
    return json.loads(payload)


def invalidate(*namespaces: str) -> None:
    """Poništava sve zapise u datim prostorima. Zvati posle uspešnog commit-a."""
    try:
        client = get_redis()
        for namespace in namespaces:
            client.incr(_version_key(namespace))
    except RedisError:
        # Izmena u bazi je već sačuvana, pa zahtev ne sme da padne. TTL ograničava zastarelost.
        log.warning("Redis nije dostupan: keš nije poništen", exc_info=True)
