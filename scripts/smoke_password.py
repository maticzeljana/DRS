import sys
import time

import redis
import requests

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5000").rstrip("/")
REDIS_URL = sys.argv[2] if len(sys.argv) > 2 else "redis://localhost:6379/0"
API = f"{BASE}/api"
OLD, NEW = "Staralozinka1", "Novalozinka2"
EMAIL = f"smoke.pass.{int(time.time())}@example.com"
results = []


def J(r):
    try:
        return r.json()
    except ValueError:
        print(f"\nServer je vratio odgovor koji nije JSON (HTTP {r.status_code}):\n{r.text[:300]}")
        sys.exit(2)


def check(name, cond, info=""):
    cond = bool(cond)
    results.append(cond)
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"   <- {info}" if not cond else ""))


def bearer(t):
    return {"Authorization": f"Bearer {t}"}


def login(password):
    return requests.post(f"{API}/auth/login", json={"email": EMAIL, "password": password}, timeout=10)


def change(token, current, new, **extra):
    return requests.put(f"{API}/users/me/password", headers=bearer(token), timeout=10,
                        json={"current_password": current, "new_password": new, **extra})


def me(token):
    return requests.get(f"{API}/users/me", headers=bearer(token), timeout=10)


try:
    requests.get(f"{API}/health", timeout=5).raise_for_status()
except requests.RequestException as exc:
    sys.exit(f"Server nije dostupan na {BASE}: {exc}\nPokreni ga sa: python -m backend.run")
r = redis.Redis.from_url(REDIS_URL, decode_responses=True)
try:
    r.ping()
except redis.RedisError as exc:
    sys.exit(f"Redis nije dostupan na {REDIS_URL}: {exc}\nPokreni ga sa: docker compose up -d")

reg = requests.post(f"{API}/auth/register", timeout=10, json={
    "first_name": "Smoke", "last_name": "Lozinka", "email": EMAIL, "password": OLD,
    "birth_date": "1999-05-17", "gender": "other", "country": "Srbija", "street": "Ulica", "street_number": "1"})
check("0. test korisnik je registrovan", reg.status_code == 201, reg.text)
token_a = J(login(OLD)).get("access_token")  # sesija A, sa nje menjamo lozinku
token_b = J(login(OLD)).get("access_token")  # sesija B (npr. drugi uređaj)

try:
    # ---- Neispravni zahtevi ------------------------------------------------------------
    res = change(token_a, "pogresna1", NEW)
    check("1. pogrešna trenutna lozinka -> 400 (ne 401) sa details.current_password",
          res.status_code == 400 and "current_password" in J(res).get("details", {}), res.text)
    check("1a. sesija ostaje živa posle pogrešne lozinke", me(token_a).status_code == 200)
    check("1b. brojač login_fail:{email} == 1", r.get(f"login_fail:{EMAIL}") == "1", r.get(f"login_fail:{EMAIL}"))

    res = change(token_a, OLD, "abc")
    check("2. slaba nova lozinka -> 400 sa details.new_password", res.status_code == 400 and "new_password" in J(res).get("details", {}), res.text)
    res = change(token_a, OLD, OLD)
    check("2a. ista nova i trenutna lozinka -> 400", res.status_code == 400 and "new_password" in J(res).get("details", {}), res.text)
    check("2b. nepoznato polje (email) -> 400", change(token_a, OLD, NEW, email="x@example.com").status_code == 400)
    check("2c. bez tokena -> 401 sa {error}", requests.put(f"{API}/users/me/password", json={"current_password": OLD, "new_password": NEW}, timeout=10).status_code == 401)
    check("2d. lozinka je i dalje stara", login(OLD).status_code == 200)

    # ---- Uspešna promena ---------------------------------------------------------------
    res = change(token_a, OLD, NEW)
    body = J(res)
    token_c = body.get("access_token")
    check("3. promena lozinke -> 200 sa novim tokenom", res.status_code == 200 and token_c and token_c != token_a, res.text)
    check("3a. brojač neuspeha je obrisan", not r.exists(f"login_fail:{EMAIL}"))
    check("3b. stari token (A) je na crnoj listi u Redis-u", len(r.keys("jwt_blacklist:*")) >= 1)
    old_me = me(token_a)
    check("3c. stari token odbijen na /api/users/me -> 401 'Sesija je završena'", old_me.status_code == 401 and "završena" in J(old_me).get("error", ""), old_me.text)
    old_loc = requests.get(f"{API}/locations", headers=bearer(token_a), timeout=10)
    check("3d. stari token odbijen i na ruti sa @jwt_required (/api/locations) -> 401", old_loc.status_code == 401, old_loc.text[:120])
    check("3e. novi token radi", me(token_c).status_code == 200)
    check("3f. prijava sa starom lozinkom -> 401", login(OLD).status_code == 401)
    check("3g. prijava sa novom lozinkom -> 200", login(NEW).status_code == 200)
    check("3h. druga sesija (B) ostaje važeća do isteka tokena (poznato ograničenje)", me(token_b).status_code == 200)

    # ---- Blokada ------------------------------------------------------------------------
    r.delete(f"login_fail:{EMAIL}")
    codes = [change(token_c, f"pogresna{i}", "Trecalozinka3").status_code for i in range(3)]
    check("4. tri pogrešne trenutne lozinke: 400, 400, 429", codes == [400, 400, 429], codes)
    blocked = change(token_c, NEW, "Trecalozinka3")
    check("4a. ispravna lozinka tokom blokade -> 429 sa Retry-After", blocked.status_code == 429 and blocked.headers.get("Retry-After", "").isdigit(), blocked.text)
    check("4b. blokada važi i za formu za prijavu (isti brojač) -> 429", login(NEW).status_code == 429)
    check("4c. login_block:{email} postoji sa TTL ~15 min", 890 < r.ttl(f"login_block:{EMAIL}") <= 900, r.ttl(f"login_block:{EMAIL}"))
finally:
    r.delete(f"login_fail:{EMAIL}", f"login_block:{EMAIL}")

print(f"\n{sum(results)}/{len(results)} prošlo")
sys.exit(0 if all(results) else 1)
