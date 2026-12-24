"""CORS iz env promenljive ALLOWED_ORIGINS (rad na više računara)."""
from backend.bootstrap.config import parse_origins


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
