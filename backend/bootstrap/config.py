import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


def parse_origins(value: str) -> list[str]:
    """ALLOWED_ORIGINS iz env-a: adrese odvojene zarezom.

    Uklanja razmake i "/" na kraju, jer browser šalje Origin bez njih
    ("http://192.168.1.10/" ne bi odgovarao "http://192.168.1.10").
    """
    return [o.strip().rstrip("/") for o in value.split(",") if o.strip()]


def parse_positive_int(name: str, value: str) -> int:
    """Parsira pozitivnu celobrojnu konfiguraciju i vraća jasnu startup grešku."""
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} mora biti pozitivan ceo broj") from exc
    if parsed <= 0:
        raise ValueError(f"{name} mora biti pozitivan ceo broj")
    return parsed


class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    MAX_CONTENT_LENGTH = 6 * 1024 * 1024
    REDIS_URL = os.getenv("REDIS_URL")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.getenv("JWT_ACCESS_MINUTES", "60")))
    LOGIN_MAX_ATTEMPTS = int(os.getenv("LOGIN_MAX_ATTEMPTS", "3"))
    LOGIN_BLOCK_MINUTES = int(os.getenv("LOGIN_BLOCK_MINUTES", "15"))
    CACHE_TTL_SECONDS = parse_positive_int("CACHE_TTL_SECONDS",os.getenv("CACHE_TTL_SECONDS", "300"),)
    ALLOWED_ORIGINS = parse_origins(os.getenv("ALLOWED_ORIGINS", "http://localhost:4200"))
