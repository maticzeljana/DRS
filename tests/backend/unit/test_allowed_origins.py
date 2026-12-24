"""CORS i numerička konfiguracija aplikacije."""
import pytest

from backend.bootstrap.config import parse_origins, parse_positive_int


def test_single_origin():
    assert parse_origins("http://localhost:4200") == ["http://localhost:4200"]


def test_multiple_origins_with_spaces_and_trailing_slash():
    value = " http://192.168.1.10 , http://192.168.1.10:80/,https://drs.vercel.app/ ,"
    assert parse_origins(value) == [
        "http://192.168.1.10",
        "http://192.168.1.10:80",
        "https://drs.vercel.app",
    ]


def test_empty_value_gives_no_origins():
    assert parse_origins("  ,  ") == []


@pytest.mark.parametrize("value", ["0", "-1", "nebroj", ""])
def test_positive_int_rejects_invalid_values(value):
    with pytest.raises(ValueError, match="CACHE_TTL_SECONDS mora biti pozitivan ceo broj"):
        parse_positive_int("CACHE_TTL_SECONDS", value)


def test_positive_int_accepts_positive_value():
    assert parse_positive_int("CACHE_TTL_SECONDS", "600") == 600
