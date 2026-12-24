"""Ocena uslova za ribolov 0–100 za svaki dan (formula koju je potvrdio profesor).

    ocena = 40% temperatura + 35% brzina vetra + 25% stabilnost pritiska

Svaki deo je ocena 0–100:
- temperatura (prosek od 06 do 20 h): idealno 12–22 °C = 100; ispod toga linearno
  pada do 0 na -2 °C, iznad toga do 0 na 32 °C.
- vetar (prosečna brzina danju): do 8 km/h = 100, linearno pada do 0 na 35 km/h.
- stabilnost pritiska: nestabilnost = veće od (dnevni raspon, promena u odnosu na
  prethodni dan); do 2 hPa = 100, linearno pada do 0 na 10 hPa.

Kategorije: 0–39 nepovoljni, 40–69 umereni, 70–100 povoljni uslovi.

Računanje se radi u ZASEBNOM PROCESU (multiprocessing, "spawn"), kao što traži
profesor. Same funkcije ispod su obične (čiste) funkcije, pa ih testovi zovu direktno.
"""
import logging
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from multiprocessing import get_context
from threading import Lock

log = logging.getLogger(__name__)

WEIGHTS = {"temperature": 0.40, "wind": 0.35, "pressure": 0.25}

TEMP_IDEAL = (12.0, 22.0)
TEMP_ZERO = (-2.0, 32.0)
WIND_FULL, WIND_ZERO = 8.0, 35.0
PRESSURE_FULL, PRESSURE_ZERO = 2.0, 10.0

CATEGORIES = [  # (najmanja ocena, šifra, naziv)
    (70, "povoljni", "Povoljni uslovi"),
    (40, "umereni", "Umereni uslovi"),
    (0, "nepovoljni", "Nepovoljni uslovi"),
]


def _linear(value: float, full: float, zero: float) -> float:
    """100 kada je value na "full" strani, 0 na "zero", linearno između."""
    if full < zero:
        if value <= full:
            return 100.0
        if value >= zero:
            return 0.0
    else:
        if value >= full:
            return 100.0
        if value <= zero:
            return 0.0
    return 100.0 * (zero - value) / (zero - full)


def temperature_score(temp: float) -> float:
    low, high = TEMP_IDEAL
    if temp < low:
        return _linear(temp, low, TEMP_ZERO[0])
    if temp > high:
        return _linear(temp, high, TEMP_ZERO[1])
    return 100.0


def wind_score(speed: float) -> float:
    return _linear(speed, WIND_FULL, WIND_ZERO)


def pressure_score(day_range: float, change: float) -> float:
    instability = max(day_range, abs(change))
    return _linear(instability, PRESSURE_FULL, PRESSURE_ZERO)


def category_for(score: int) -> tuple[str, str]:
    for minimum, code, label in CATEGORIES:
        if score >= minimum:
            return code, label
    return CATEGORIES[-1][1], CATEGORIES[-1][2]


def _limiting_factor(day: dict, parts: dict) -> str:
    """Rečenica o delu koji najviše kvari ocenu (za preporuku)."""
    weakest = min(parts, key=parts.get)
    if weakest == "temperature":
        if day["temperature"]["avg"] < TEMP_IDEAL[0]:
            return "voda je hladna, pa je riba manje aktivna"
        return "vrućina je, pa je bolje pecati rano ujutru ili predveče"
    if weakest == "wind":
        return "jak vetar otežava zabacivanje i praćenje plovka"
    return "pritisak se naglo menja, pa riba slabije grize"


def recommendation_for(code: str, day: dict, parts: dict) -> str:
    if code == "povoljni":
        if min(parts.values()) >= 70:
            return "Odlični uslovi za ribolov, iskoristite dan."
        return f"Uslovi su povoljni, ali {_limiting_factor(day, parts)}."
    if code == "umereni":
        return f"Ribolov je moguć, ali {_limiting_factor(day, parts)}."
    return f"Bolje odložiti izlazak: {_limiting_factor(day, parts)}."


def score_day(day: dict) -> dict:
    """Jedan dan (iz parse_forecast) -> isti dan dopunjen ocenom, kategorijom i preporukom."""
    parts = {
        "temperature": temperature_score(day["temperature"]["avg"]),
        "wind": wind_score(day["wind"]["speed_avg"]),
        "pressure": pressure_score(
            day["pressure"]["max"] - day["pressure"]["min"], day["pressure"]["change"]
        ),
    }
    score = round(sum(WEIGHTS[k] * parts[k] for k in WEIGHTS))
    code, label = category_for(score)
    return {
        **day,
        "score": score,
        "category": code,
        "category_label": label,
        "recommendation": recommendation_for(code, day, parts),
        "components": {k: round(v) for k, v in parts.items()},
    }


def score_days(days: list[dict]) -> list[dict]:
    return [score_day(day) for day in days]


# --- zasebni proces -----------------------------------------------------------

_executor: ProcessPoolExecutor | None = None
_executor_lock = Lock()


def _get_executor() -> ProcessPoolExecutor:
    """Jedan proces za ocenjivanje, pravi se pri prvom pozivu i ostaje spreman."""
    global _executor
    with _executor_lock:
        if _executor is None:
            _executor = ProcessPoolExecutor(max_workers=1, mp_context=get_context("spawn"))
        return _executor


def _reset_executor() -> None:
    global _executor
    with _executor_lock:
        if _executor is not None:
            _executor.shutdown(wait=False, cancel_futures=True)
        _executor = None


def score_in_process(days: list[dict], timeout: float) -> list[dict]:
    """Računa ocene u zasebnom procesu i čeka rezultat najviše `timeout` sekundi.

    Ako proces padne ili ne odgovori na vreme, ocena se izračuna u trenutnom
    procesu, da korisnik ipak dobije prognozu (to se beleži u log).
    """
    try:
        return _get_executor().submit(score_days, days).result(timeout=timeout)
    except BrokenProcessPool:
        log.exception("Proces za ocenu prognoze je pao; pravi se novi.")
        _reset_executor()
    except Exception:  # timeout ili greška pri pokretanju procesa
        log.exception("Ocena prognoze u zasebnom procesu nije uspela.")
    return score_days(days)
