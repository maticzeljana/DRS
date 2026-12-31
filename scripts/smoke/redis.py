"""
Skripta pravi sopstvenog test korisnika (smoke.redis.<vreme>@example.com), pa seed
korisnici ostaju neblokirani, i na kraju briše ključeve koje je napravila.
"""
import sys
import time

import redis
import requests

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5000").rstrip("/")
REDIS_URL = sys.argv[2] if len(sys.argv) > 2 else "redis://localhost:6379/0"
API = f"{BASE}/api"
PASSWORD = "Lozinka123"
RUN = int(time.time())
EMAIL = f"smoke.redis.{RUN}@example.com"
UNKNOWN = f"smoke.nema.{RUN}@example.com"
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


def login(email, password):
    return requests.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=10)


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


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
    "first_name": "Smoke", "last_name": "Redis", "email": EMAIL, "password": PASSWORD,
    "birth_date": "1999-05-17", "gender": "other", "country": "Srbija", "street": "Ulica", "street_number": "1"})
check("0. test korisnik je registrovan", reg.status_code == 201, reg.text)

created_keys = [f"login_fail:{EMAIL}", f"login_block:{EMAIL}", f"login_fail:{UNKNOWN}", f"login_block:{UNKNOWN}"]
try:
    # ---- Blokada prijave ------------------------------------------------------------
    r1, r2 = login(EMAIL, "pogresna1"), login(EMAIL, "pogresna2")
    check("1. prvi i drugi pogrešan pokušaj -> 401", r1.status_code == 401 and r2.status_code == 401, (r1.text, r2.text))
    check("1a. brojač login_fail:{email} == 2 i ima TTL", r.get(f"login_fail:{EMAIL}") == "2" and 0 < r.ttl(f"login_fail:{EMAIL}") <= 900,
          (r.get(f"login_fail:{EMAIL}"), r.ttl(f"login_fail:{EMAIL}")))

    r3 = login(EMAIL, "pogresna3")
    b = J(r3)
    check("2. treći pogrešan pokušaj -> 429", r3.status_code == 429, r3.text)
    check("2a. odgovor ima retry_after ~900 i zaglavlje Retry-After", 890 < b.get("retry_after", 0) <= 900 and r3.headers.get("Retry-After", "0").isdigit(), (b, dict(r3.headers)))
    check("2b. poruka pominje 15 min", "15 min" in b.get("error", ""), b)
    check("2c. login_block:{email} postoji sa TTL ~15 min, a brojač je obrisan",
          890 < r.ttl(f"login_block:{EMAIL}") <= 900 and not r.exists(f"login_fail:{EMAIL}"),
          (r.ttl(f"login_block:{EMAIL}"), r.exists(f"login_fail:{EMAIL}")))

    r4 = login(EMAIL, PASSWORD)
    check("3. ispravna lozinka tokom blokade -> 429 i bez tokena", r4.status_code == 429 and "access_token" not in J(r4), r4.text)
    check("3a. razlika u velikim slovima ne zaobilazi blokadu", login(f"  {EMAIL.upper()} ", PASSWORD).status_code == 429)
    check("3b. seed korisnik nije blokiran", login("author@fishing.local", "Test1234!").status_code == 200)

    r.delete(f"login_block:{EMAIL}")  # isto što Redis uradi kad istekne TTL (15 min)
    check("4. kad blokada istekne, prijava ponovo radi", login(EMAIL, PASSWORD).status_code == 200)

    login(EMAIL, "x"), login(EMAIL, "y")
    ok = login(EMAIL, PASSWORD)
    after = login(EMAIL, "z")
    check("5. uspešna prijava briše brojač (posle nje opet 401, ne 429)", ok.status_code == 200 and after.status_code == 401, (ok.status_code, after.status_code))
    r.delete(f"login_fail:{EMAIL}")

    codes = [login(UNKNOWN, "x").status_code for _ in range(3)]
    check("6. i nepostojeći imejl se blokira posle 3 pokušaja (401, 401, 429)", codes == [401, 401, 429], codes)

    # ---- Odjava ---------------------------------------------------------------------
    tok = J(login(EMAIL, PASSWORD)).get("access_token")
    other = J(login(EMAIL, PASSWORD)).get("access_token")
    check("7. token radi pre odjave", requests.get(f"{API}/users/me", headers=bearer(tok), timeout=10).status_code == 200)

    out = requests.post(f"{API}/auth/logout", headers=bearer(tok), timeout=10)
    check("8. POST /api/auth/logout -> 200", out.status_code == 200, out.text)
    keys = r.keys("jwt_blacklist:*")
    mine = [k for k in keys if 0 < r.ttl(k) <= 3600]
    check("8a. u Redis-u postoji jwt_blacklist:{jti} sa TTL <= trajanje tokena", len(mine) >= 1, keys)

    me = requests.get(f"{API}/users/me", headers=bearer(tok), timeout=10)
    check("9. odjavljen token odbijen na /api/users/me -> 401 {error}", me.status_code == 401 and "završena" in J(me).get("error", ""), me.text)
    loc = requests.get(f"{API}/locations", headers=bearer(tok), timeout=10)
    check("9a. odjavljen token odbijen i na ruti sa @jwt_required (/api/locations) -> 401", loc.status_code == 401, loc.text[:150])
    check("9b. drugi token istog korisnika i dalje radi", requests.get(f"{API}/users/me", headers=bearer(other), timeout=10).status_code == 200)
    check("9c. ponovljena odjava istim tokenom -> 401", requests.post(f"{API}/auth/logout", headers=bearer(tok), timeout=10).status_code == 401)
    check("9d. odjava bez tokena -> 401", requests.post(f"{API}/auth/logout", timeout=10).status_code == 401)
    check("9e. GET na /logout -> 405", requests.get(f"{API}/auth/logout", headers=bearer(other), timeout=10).status_code == 405)
    requests.post(f"{API}/auth/logout", headers=bearer(other), timeout=10)
finally:
    r.delete(*created_keys)

print(f"\n{sum(results)}/{len(results)} prošlo")
sys.exit(0 if all(results) else 1)
