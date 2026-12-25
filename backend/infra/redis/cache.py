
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

    
    payload = json.dumps(loader())

    if full_key is not None:
        try:
            get_redis().set(full_key, payload, ex=ttl)
        except RedisError:
            log.warning("Redis nije dostupan: podatak nije keširan", exc_info=True)

   
    return json.loads(payload)


def invalidate(*namespaces: str) -> None:
    """Poništava sve zapise u datim prostorima. Zvati posle uspešnog commit-a."""
    try:
        client = get_redis()
        for namespace in namespaces:
            client.incr(_version_key(namespace))
    except RedisError:
       
        log.warning("Redis nije dostupan: keš nije poništen", exc_info=True)
