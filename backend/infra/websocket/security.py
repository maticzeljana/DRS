from flask import current_app
from redis import Redis
from redis.exceptions import RedisError


def is_token_blacklisted(jti: str) -> bool:
    # STUB(Željana): kada zajednički Redis klijent i provera odjave budu gotovi,
    # koristiti njih umesto ovog privremenog adaptera.
    # Ugovor iz plana rada: jwt_blacklist:{jti}, TTL do isteka tokena.
    url = current_app.config.get("REDIS_URL")
    if not url:
        raise RedisError("REDIS_URL nije konfigurisan.")
    with Redis.from_url(url, socket_connect_timeout=2, socket_timeout=2) as client:
        return bool(client.exists(f"jwt_blacklist:{jti}"))
