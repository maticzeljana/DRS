"""Podešavanja prognoze iz env promenljivih (vrednosti u zagradi su podrazumevane).

Čitaju se pri svakom pozivu, pa testovi mogu da ih menjaju preko monkeypatch.setenv.
"""
import os
from dataclasses import dataclass


DEFAULT_API_URL = "https://api.open-meteo.com/v1/forecast"


def _int(name: str, default: int, low: int, high: int) -> int:
    try:
        value = int(os.getenv(name, default))
    except ValueError:
        value = default
    return max(low, min(high, value))


def _float(name: str, default: float, low: float, high: float) -> float:
    try:
        value = float(os.getenv(name, default))
    except ValueError:
        value = default
    return max(low, min(high, value))


@dataclass(frozen=True)
class WeatherSettings:
    api_url: str            # adresa Open-Meteo API-ja
    timeout: float          # sekunde čekanja na odgovor API-ja
    forecast_days: int      # broj dana prognoze (3–5)
    fresh_ttl: int          # koliko dugo je keširana prognoza "sveža" (sekunde)
    last_good_ttl: int      # koliko dugo čuvamo poslednju uspešnu prognozu (sekunde)
    breaker_failures: int   # posle koliko uzastopnih grešaka se breaker otvara
    breaker_reset: int      # koliko sekundi breaker ostaje otvoren pre probe (half-open)
    scoring_timeout: float  # najduže čekanje na proces koji računa ocenu (sekunde)


def weather_settings() -> WeatherSettings:
    return WeatherSettings(
        # "or": i prazna vrednost (WEATHER_API_URL= u compose.yaml) daje podrazumevanu adresu.
        api_url=(os.getenv("WEATHER_API_URL") or "").strip() or DEFAULT_API_URL,
        timeout=_float("WEATHER_TIMEOUT_SECONDS", 5.0, 0.5, 30.0),
        forecast_days=_int("WEATHER_FORECAST_DAYS", 5, 3, 5),
        fresh_ttl=_int("WEATHER_CACHE_TTL_SECONDS", 900, 30, 86_400),
        last_good_ttl=_int("WEATHER_LAST_GOOD_TTL_SECONDS", 604_800, 3_600, 2_592_000),
        breaker_failures=_int("WEATHER_BREAKER_FAILURES", 3, 1, 20),
        breaker_reset=_int("WEATHER_BREAKER_RESET_SECONDS", 60, 5, 3_600),
        scoring_timeout=_float("WEATHER_SCORING_TIMEOUT_SECONDS", 10.0, 1.0, 60.0),
    )
