"""Prognoza za lokaciju: keš -> circuit breaker -> Open-Meteo -> ocena -> keš.

Redosled pri svakom zahtevu:
1. Svež keš za koordinate lokacije postoji?  -> vrati ga (stale = false).
2. Breaker dozvoljava poziv? -> pozovi API, izračunaj ocene u zasebnom procesu,
   upiši u keš (svež + poslednji uspešan) i vrati (stale = false).
3. API ne radi ili je breaker otvoren -> vrati poslednju uspešnu prognozu
   sa stale = true i porukom da je zastarela.
4. Nema ni toga -> available = false i poruka da prognoza nije dostupna.

Stranica lokacije zato radi i kada je vremenski API ugašen.
"""
import logging
from datetime import datetime, timezone

from sqlalchemy import text

from backend.bootstrap.extensions import db
from backend.domain import NotFoundError
from backend.infra.weather import cache
from backend.infra.weather.circuit_breaker import CircuitBreaker
from backend.infra.weather.config import weather_settings
from backend.infra.weather.errors import WeatherError
from backend.infra.weather.open_meteo import fetch_forecast, parse_forecast
from backend.infra.weather.scoring import score_in_process
from backend.services.ids import is_db_id

log = logging.getLogger(__name__)

UNITS = {"temperature": "°C", "wind_speed": "km/h", "wind_direction": "°", "pressure": "hPa"}

MESSAGE_STALE = (
    "Prognoza trenutno ne može da se osveži. Prikazana je poslednja "
    "uspešno preuzeta prognoza, pa podaci možda nisu ažurni."
)
MESSAGE_UNAVAILABLE = "Prognoza trenutno nije dostupna. Pokušajte ponovo kasnije."


def _breaker() -> CircuitBreaker:
    settings = weather_settings()
    return CircuitBreaker(
        "open-meteo",
        failure_threshold=settings.breaker_failures,
        reset_seconds=settings.breaker_reset,
    )


def _location(location_id: int):
    """Naziv i koordinate lokacije (SQL, bez uvoza Jovaninog modela)."""
    row = None
    if is_db_id(location_id):
        row = db.session.execute(
            text("SELECT id, name, latitude, longitude FROM locations WHERE id = :id"),
            {"id": location_id},
        ).mappings().first()
    if row is None:
        raise NotFoundError("Lokacija ne postoji.")
    return row


def _fetch_and_score(latitude: float, longitude: float) -> dict:
    settings = weather_settings()
    raw = fetch_forecast(
        latitude, longitude,
        days=settings.forecast_days, timeout=settings.timeout, url=settings.api_url,
    )
    days = score_in_process(parse_forecast(raw), timeout=settings.scoring_timeout)
    return {"fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "days": days}


def _payload(location, forecast: dict | None, *, stale: bool, message: str | None) -> dict:
    return {
        "location_id": location["id"],
        "location_name": location["name"],
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "available": forecast is not None,
        "stale": stale,
        "message": message,
        "fetched_at": forecast["fetched_at"] if forecast else None,
        "source": "Open-Meteo",
        "units": UNITS,
        "days": forecast["days"] if forecast else [],
    }


def get_location_weather(location_id: int) -> dict:
    location = _location(location_id)
    settings = weather_settings()
    key = cache.coords_key(location["latitude"], location["longitude"])

    fresh = cache.get_fresh(key)
    if fresh is not None:
        return _payload(location, fresh, stale=False, message=None)

    breaker = _breaker()
    if breaker.allow_request():
        try:
            forecast = _fetch_and_score(location["latitude"], location["longitude"])
        except WeatherError as exc:
            breaker.record_failure()
            log.warning("Prognoza za lokaciju %s nije preuzeta: %s", location_id, exc)
        else:
            breaker.record_success()
            cache.store(key, forecast, fresh_ttl=settings.fresh_ttl, last_good_ttl=settings.last_good_ttl)
            return _payload(location, forecast, stale=False, message=None)

    last_good = cache.get_last_good(key)
    if last_good is not None:
        return _payload(location, last_good, stale=True, message=MESSAGE_STALE)
    return _payload(location, None, stale=False, message=MESSAGE_UNAVAILABLE)
