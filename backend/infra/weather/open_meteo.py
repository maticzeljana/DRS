"""Klijent za Open-Meteo (https://open-meteo.com): preuzima i sređuje prognozu.

Iz API-ja tražimo podatke po satu (temperatura, brzina i pravac vetra, pritisak) i
dnevne vrednosti, pa za svaki dan računamo ono što treba za prikaz i ocenu.
"""
from statistics import mean

import requests

from .errors import WeatherApiError, WeatherTimeoutError

HOURLY = "temperature_2m,wind_speed_10m,wind_direction_10m,pressure_msl"
DAILY = "temperature_2m_max,temperature_2m_min,wind_speed_10m_max,wind_direction_10m_dominant"

# Sati koji ulaze u "dnevni" prosek: ribolov je uglavnom danju (06–20 h).
DAY_HOURS = range(6, 21)

COMPASS = ["S", "SI", "I", "JI", "J", "JZ", "Z", "SZ"]  # sever, severoistok, ...


def direction_label(degrees: float | None) -> str | None:
    """Pravac vetra u stepenima -> oznaka strane sveta (0° = S, 90° = I, ...)."""
    if degrees is None:
        return None
    return COMPASS[round((degrees % 360) / 45) % 8]


def fetch_forecast(latitude: float, longitude: float, *, days: int, timeout: float, url: str) -> dict:
    """Jedan poziv API-ja. Baca WeatherTimeoutError ili WeatherApiError."""
    params = {
        "latitude": round(latitude, 4),
        "longitude": round(longitude, 4),
        "hourly": HOURLY,
        "daily": DAILY,
        "forecast_days": days,
        "timezone": "auto",       # datumi po lokalnom vremenu lokacije
        "wind_speed_unit": "kmh",
    }
    try:
        response = requests.get(url, params=params, timeout=timeout)
    except requests.Timeout as exc:
        raise WeatherTimeoutError(f"Open-Meteo nije odgovorio za {timeout} s.") from exc
    except requests.RequestException as exc:
        raise WeatherApiError(f"Open-Meteo nije dostupan: {type(exc).__name__}.") from exc

    if response.status_code != 200:
        raise WeatherApiError(f"Open-Meteo je vratio status {response.status_code}.")
    try:
        return response.json()
    except ValueError as exc:
        raise WeatherApiError("Open-Meteo je vratio neispravan JSON.") from exc


def _round(value: float | None, digits: int = 1) -> float | None:
    return None if value is None else round(value, digits)


def _clean(values: list) -> list[float]:
    return [v for v in values if v is not None]


def parse_forecast(raw: dict) -> list[dict]:
    """Odgovor API-ja -> lista dana sa temperaturom, vetrom i pritiskom.

    Baca WeatherApiError ako u odgovoru fale potrebni podaci.
    """
    try:
        hourly = raw["hourly"]
        daily = raw["daily"]
        times = hourly["time"]
        columns = {k: hourly[k] for k in ("temperature_2m", "wind_speed_10m", "pressure_msl")}
        dates = daily["time"]
    except (KeyError, TypeError) as exc:
        raise WeatherApiError("U odgovoru Open-Meteo nedostaju podaci.") from exc

    # Grupisanje satnih vrednosti po datumu ("2026-12-24T13:00" -> "2026-12-24").
    by_date: dict[str, dict[str, list]] = {}
    for i, stamp in enumerate(times):
        date, hour = stamp[:10], int(stamp[11:13])
        bucket = by_date.setdefault(date, {"temp_day": [], "wind_day": [], "pressure": []})
        if hour in DAY_HOURS:
            bucket["temp_day"].append(columns["temperature_2m"][i])
            bucket["wind_day"].append(columns["wind_speed_10m"][i])
        bucket["pressure"].append(columns["pressure_msl"][i])

    days: list[dict] = []
    previous_pressure: float | None = None
    for index, date in enumerate(dates):
        bucket = by_date.get(date)
        temps, winds, pressures = (
            (_clean(bucket["temp_day"]), _clean(bucket["wind_day"]), _clean(bucket["pressure"]))
            if bucket else ([], [], [])
        )
        if not temps or not winds or not pressures:
            continue  # dan bez podataka preskačemo
        pressure_avg = mean(pressures)
        direction = daily.get("wind_direction_10m_dominant", [None] * len(dates))[index]
        days.append({
            "date": date,
            "temperature": {
                "min": _round(daily.get("temperature_2m_min", [None] * len(dates))[index]),
                "max": _round(daily.get("temperature_2m_max", [None] * len(dates))[index]),
                "avg": _round(mean(temps)),  # prosek od 06 do 20 h
            },
            "wind": {
                "speed_avg": _round(mean(winds)),
                "speed_max": _round(daily.get("wind_speed_10m_max", [None] * len(dates))[index]),
                "direction_deg": None if direction is None else round(direction),
                "direction_label": direction_label(direction),
            },
            "pressure": {
                "avg": _round(pressure_avg),
                "min": _round(min(pressures)),
                "max": _round(max(pressures)),
                # promena dnevnog proseka u odnosu na prethodni dan (prvi dan: 0)
                "change": _round(0.0 if previous_pressure is None else pressure_avg - previous_pressure),
            },
        })
        previous_pressure = pressure_avg

    if not days:
        raise WeatherApiError("Open-Meteo nije vratio nijedan dan prognoze.")
    return days
