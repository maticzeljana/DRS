"""Prognoza: Open-Meteo klijent, circuit breaker, keš, ocena i ruta /weather.

Testovi ne zovu pravi API: requests.get je zamenjen, a Redis je fakeredis
(fixture fake_redis iz conftest.py). Fixture open_meteo_banatska_palanka.json
je pravi odgovor Open-Meteo API-ja za Dunav kod Banatske Palanke (5 dana).
"""
import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import requests
from flask_jwt_extended import create_access_token

from backend.infra.weather import cache, open_meteo, scoring
from backend.infra.weather.circuit_breaker import CLOSED, HALF_OPEN, OPEN, CircuitBreaker
from backend.infra.weather.errors import WeatherApiError, WeatherTimeoutError
from backend.infra.redis import RedisError
from backend.services import weather_service

FIXTURE = json.loads(
    (Path(__file__).parent.parent / "fixtures" / "open_meteo_banatska_palanka.json").read_text("utf-8")
)
LOCATION = {"id": 1, "name": "Dunav kod Banatske Palanke", "latitude": 44.8167, "longitude": 21.3333}
KEY = cache.coords_key(LOCATION["latitude"], LOCATION["longitude"])


class FakeResponse:
    def __init__(self, status=200, payload=None):
        self.status_code = status
        self._payload = payload

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


@pytest.fixture
def api(monkeypatch):
    """Zamena za requests.get; podrazumevano vraća pravi odgovor iz fixture-a."""
    get = MagicMock(return_value=FakeResponse(200, FIXTURE))
    monkeypatch.setattr(open_meteo.requests, "get", get)
    return get


@pytest.fixture
def location(monkeypatch):
    monkeypatch.setattr(weather_service, "_location", lambda location_id: LOCATION)


@pytest.fixture(autouse=True)
def inline_scoring(monkeypatch):
    """U većini testova ocena se računa odmah (proces se testira posebno)."""
    monkeypatch.setattr(weather_service, "score_in_process", lambda days, timeout: scoring.score_days(days))


# --- Open-Meteo klijent i parsiranje ---------------------------------------------

def test_parse_real_response_gives_five_days_with_all_parameters():
    days = open_meteo.parse_forecast(FIXTURE)

    assert [d["date"] for d in days] == FIXTURE["daily"]["time"]
    first = days[0]
    assert first["temperature"] == {"min": 1.1, "max": 7.4, "avg": 4.1}
    assert first["wind"]["speed_max"] == 7.2
    assert first["wind"]["direction_deg"] == 303 and first["wind"]["direction_label"] == "SZ"
    assert first["pressure"]["min"] == 1019.8 and first["pressure"]["max"] == 1024.7
    assert first["pressure"]["change"] == 0.0           # prvi dan nema prethodnog
    assert days[2]["pressure"]["change"] > 5             # 26.12. pritisak naglo raste


def test_request_uses_timeout_and_all_parameters(api):
    open_meteo.fetch_forecast(44.8167, 21.3333, days=5, timeout=4.0, url="https://example/forecast")

    _, kwargs = api.call_args
    assert kwargs["timeout"] == 4.0
    params = kwargs["params"]
    assert params["forecast_days"] == 5 and params["timezone"] == "auto"
    for name in ("temperature_2m", "wind_speed_10m", "wind_direction_10m", "pressure_msl"):
        assert name in params["hourly"]


def test_timeout_raises_weather_timeout(api):
    api.side_effect = requests.Timeout()
    with pytest.raises(WeatherTimeoutError):
        open_meteo.fetch_forecast(1, 2, days=5, timeout=1, url="https://example")


@pytest.mark.parametrize("response", [FakeResponse(500, {}), FakeResponse(200, None)])
def test_bad_status_or_json_raises_api_error(api, response):
    api.return_value = response
    with pytest.raises(WeatherApiError):
        open_meteo.fetch_forecast(1, 2, days=5, timeout=1, url="https://example")


def test_parse_rejects_response_without_data():
    with pytest.raises(WeatherApiError):
        open_meteo.parse_forecast({"error": True})


@pytest.mark.parametrize("deg, label", [(0, "S"), (44, "SI"), (90, "I"), (180, "J"), (270, "Z"), (359, "S")])
def test_direction_label(deg, label):
    assert open_meteo.direction_label(deg) == label


# --- ocena 0–100 -------------------------------------------------------------------

def day(temp=17.0, wind=5.0, p_min=1015.0, p_max=1016.0, change=0.0):
    return {
        "date": "2026-06-01",
        "temperature": {"min": temp - 5, "max": temp + 5, "avg": temp},
        "wind": {"speed_avg": wind, "speed_max": wind + 5, "direction_deg": 0, "direction_label": "S"},
        "pressure": {"avg": (p_min + p_max) / 2, "min": p_min, "max": p_max, "change": change},
    }


def test_ideal_day_is_100_and_favorable():
    result = scoring.score_day(day())
    assert result["score"] == 100 and result["category"] == "povoljni"
    assert result["components"] == {"temperature": 100, "wind": 100, "pressure": 100}


def test_formula_uses_weights_40_35_25():
    # temperatura 100, vetar 0 (35 km/h), pritisak 100 -> 40 + 0 + 25 = 65
    assert scoring.score_day(day(wind=35))["score"] == 65
    # temperatura 0 (-2 °C), vetar 100, pritisak 100 -> 0 + 35 + 25 = 60
    assert scoring.score_day(day(temp=-2))["score"] == 60
    # temperatura 100, vetar 100, pritisak 0 (raspon 10 hPa) -> 40 + 35 + 0 = 75
    assert scoring.score_day(day(p_min=1010, p_max=1020))["score"] == 75


def test_partial_components_are_linear():
    assert scoring.temperature_score(5.0) == pytest.approx(50.0)    # pola puta od -2 do 12
    assert scoring.temperature_score(27.0) == pytest.approx(50.0)   # pola puta od 22 do 32
    assert scoring.wind_score(21.5) == pytest.approx(50.0)
    assert scoring.pressure_score(1.0, 6.0) == pytest.approx(50.0)  # odlučuje veća nestabilnost


@pytest.mark.parametrize("score, code", [(0, "nepovoljni"), (39, "nepovoljni"), (40, "umereni"),
                                         (69, "umereni"), (70, "povoljni"), (100, "povoljni")])
def test_category_boundaries(score, code):
    assert scoring.category_for(score)[0] == code


def test_favorable_day_with_weak_part_mentions_it():
    result = scoring.score_day(day(temp=4))      # ukupno povoljno, ali hladno
    assert result["category"] == "povoljni"
    assert result["recommendation"].startswith("Uslovi su povoljni, ali voda je hladna")


def test_recommendation_names_the_limiting_factor():
    assert "vetar" in scoring.score_day(day(wind=34))["recommendation"]
    assert "hladna" in scoring.score_day(day(temp=0))["recommendation"]
    assert "pritisak" in scoring.score_day(day(wind=20, change=9))["recommendation"]


def test_scoring_runs_in_a_separate_process():
    executor = scoring._get_executor()
    assert executor.submit(os.getpid).result(timeout=30) != os.getpid()
    days = open_meteo.parse_forecast(FIXTURE)
    assert scoring.score_in_process(days, timeout=30) == scoring.score_days(days)


# --- circuit breaker ---------------------------------------------------------------

@pytest.fixture
def clock():
    return SimpleNamespace(now=1000.0)


@pytest.fixture
def breaker(clock):
    return CircuitBreaker("test", failure_threshold=3, reset_seconds=60, clock=lambda: clock.now)


def test_breaker_opens_after_threshold(breaker):
    for _ in range(2):
        breaker.record_failure()
        assert breaker.state() == CLOSED and breaker.allow_request()
    breaker.record_failure()
    assert breaker.state() == OPEN and not breaker.allow_request()


def test_success_resets_failure_count(breaker):
    breaker.record_failure()
    breaker.record_failure()
    breaker.record_success()
    breaker.record_failure()
    assert breaker.state() == CLOSED


def test_half_open_lets_exactly_one_trial_then_closes_on_success(breaker, clock):
    for _ in range(3):
        breaker.record_failure()
    clock.now += 60
    assert breaker.state() == HALF_OPEN
    assert breaker.allow_request() is True
    assert breaker.allow_request() is False   # drugi zahtev čeka ishod probe
    breaker.record_success()
    assert breaker.state() == CLOSED and breaker.allow_request()


def test_failed_trial_reopens_for_new_pause(breaker, clock):
    for _ in range(3):
        breaker.record_failure()
    clock.now += 60
    assert breaker.allow_request()
    breaker.record_failure()
    assert breaker.state() == OPEN
    clock.now += 59
    assert not breaker.allow_request()
    clock.now += 1
    assert breaker.state() == HALF_OPEN


def test_breaker_state_lives_in_redis(fake_redis, breaker):
    for _ in range(3):
        breaker.record_failure()
    assert fake_redis.hget("breaker:test", "state") == OPEN
    other = CircuitBreaker("test", failure_threshold=3, reset_seconds=60, clock=lambda: 1000.0)
    assert other.state() == OPEN   # druga instanca (nit, proces) vidi isto stanje


def test_breaker_allows_calls_when_redis_is_down():
    def broken():
        raise RedisError("down")
    b = CircuitBreaker("x", failure_threshold=1, reset_seconds=60, redis_getter=broken)
    b.record_failure()
    assert b.state() == CLOSED and b.allow_request()


# --- servis: keš, timeout, otvoren breaker, prazan keš ------------------------------

def test_success_returns_fresh_forecast_and_fills_both_cache_levels(api, location, fake_redis):
    data = weather_service.get_location_weather(1)

    assert data["available"] and not data["stale"] and data["message"] is None
    assert len(data["days"]) == 5 and 0 <= data["days"][0]["score"] <= 100
    assert data["units"]["pressure"] == "hPa"
    assert 0 < fake_redis.ttl(f"weather:fresh:{KEY}") <= 900
    assert fake_redis.ttl(f"weather:last:{KEY}") > 900


def test_fresh_cache_skips_the_api(api, location):
    weather_service.get_location_weather(1)
    weather_service.get_location_weather(1)
    assert api.call_count == 1


def test_timeout_with_last_good_returns_stale_forecast(api, location, fake_redis):
    weather_service.get_location_weather(1)
    fake_redis.delete(f"weather:fresh:{KEY}")          # svež keš istekao
    api.side_effect = requests.Timeout()

    data = weather_service.get_location_weather(1)

    assert data["available"] and data["stale"]
    assert data["message"] == weather_service.MESSAGE_STALE
    assert len(data["days"]) == 5
    assert fake_redis.hget("breaker:open-meteo", "failures") == "1"


def test_empty_cache_and_api_down_returns_unavailable(api, location):
    api.side_effect = requests.ConnectionError()

    data = weather_service.get_location_weather(1)

    assert data["available"] is False and data["stale"] is False
    assert data["message"] == weather_service.MESSAGE_UNAVAILABLE and data["days"] == []


def test_open_breaker_does_not_call_the_api(api, location, monkeypatch):
    monkeypatch.setenv("WEATHER_BREAKER_FAILURES", "3")
    api.side_effect = requests.Timeout()
    for _ in range(3):
        weather_service.get_location_weather(1)
    assert api.call_count == 3

    data = weather_service.get_location_weather(1)

    assert api.call_count == 3                        # breaker otvoren: API se ne zove
    assert data["available"] is False and data["message"] == weather_service.MESSAGE_UNAVAILABLE


def test_open_breaker_with_last_good_returns_stale(api, location, fake_redis):
    weather_service.get_location_weather(1)
    fake_redis.delete(f"weather:fresh:{KEY}")
    CircuitBreaker("open-meteo", failure_threshold=1, reset_seconds=60).record_failure()
    api.reset_mock()

    data = weather_service.get_location_weather(1)

    api.assert_not_called()
    assert data["stale"] and data["available"]


def test_redis_down_still_returns_forecast(api, location, monkeypatch):
    def broken():
        raise RedisError("down")
    monkeypatch.setattr(cache, "get_redis", broken)
    from backend.infra.weather import circuit_breaker
    monkeypatch.setattr(circuit_breaker, "get_redis", broken)

    data = weather_service.get_location_weather(1)

    assert data["available"] and not data["stale"]


# --- ruta ----------------------------------------------------------------------------

@pytest.fixture
def existing_user(monkeypatch):
    from backend.infra.security import auth

    user = SimpleNamespace(id=1)
    session = SimpleNamespace(get=lambda model, pk: user if pk == 1 else None)
    monkeypatch.setattr(auth, "db", SimpleNamespace(session=session))


@pytest.fixture
def auth_header(app, existing_user):
    with app.app_context():
        return {"Authorization": f"Bearer {create_access_token(identity='1')}"}


def test_route_returns_forecast_json(client, auth_header, api, location):
    res = client.get("/api/locations/1/weather", headers=auth_header)

    assert res.status_code == 200
    body = res.get_json()
    assert body["location_name"] == LOCATION["name"]
    assert set(body["days"][0]) >= {"date", "temperature", "wind", "pressure", "score",
                                     "category", "category_label", "recommendation"}


def test_route_returns_200_with_message_when_api_is_down(client, auth_header, api, location):
    api.side_effect = requests.Timeout()
    res = client.get("/api/locations/1/weather", headers=auth_header)
    assert res.status_code == 200 and res.get_json()["available"] is False


def test_route_unknown_or_huge_location_is_404(client, auth_header):
    res = client.get("/api/locations/99999999999/weather", headers=auth_header)
    assert res.status_code == 404 and res.get_json()["error"] == "Lokacija ne postoji."


def test_route_requires_login(client):
    assert client.get("/api/locations/1/weather").status_code == 401


def test_empty_env_values_use_defaults(monkeypatch):
    """Prazne promenljive iz compose.yaml (npr. WEATHER_API_URL=) daju podrazumevane vrednosti."""
    from backend.infra.weather.config import DEFAULT_API_URL, weather_settings

    for name in ("WEATHER_API_URL", "WEATHER_TIMEOUT_SECONDS", "WEATHER_FORECAST_DAYS"):
        monkeypatch.setenv(name, "")
    settings = weather_settings()
    assert settings.api_url == DEFAULT_API_URL
    assert settings.timeout == 5.0
    assert settings.forecast_days == 5
