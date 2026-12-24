class WeatherError(Exception):
    """Prognoza nije preuzeta (API ne radi, sporo odgovara ili vraća loše podatke)."""


class WeatherTimeoutError(WeatherError):
    """API nije odgovorio u zadatom roku (timeout)."""


class WeatherApiError(WeatherError):
    """API je vratio grešku ili odgovor koji ne razumemo."""


class CircuitOpenError(WeatherError):
    """Circuit breaker je otvoren: API se ne poziva dok ne prođe pauza."""
