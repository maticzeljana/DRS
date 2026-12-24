"""Proba keša na pravom Redis-u:  python -m scripts.smoke_cache"""

from backend.bootstrap import create_app
from backend.infra.redis.cache import get_or_load, invalidate

calls = 0


def loader():
    global calls
    calls += 1
    print("   -> čitam iz 'baze'")
    return {"broj_citanja": calls}


with create_app().app_context():
    invalidate("smoke")
    print("1. prvo čitanje:", get_or_load("smoke", "proba", 60, loader))
    print("2. drugo čitanje:", get_or_load("smoke", "proba", 60, loader))
    invalidate("smoke")
    print("3. posle invalidacije:", get_or_load("smoke", "proba", 60, loader))
    print(f"\nČitanja iz baze: {calls}  (sa Redis-om treba 2, bez njega 3)")
