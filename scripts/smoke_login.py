"""Proba prijave. Pokreće se dok backend radi i posle `flask ... seed`.

    python scripts/smoke_login.py
    python scripts/smoke_login.py http://localhost:5000 Test1234!

Lozinka seed korisnika je SEED_PASSWORD iz .env (podrazumevano Test1234!).
"""
import sys
import time

import requests

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5000").rstrip("/")
PASSWORD = sys.argv[2] if len(sys.argv) > 2 else "Test1234!"
LOGIN = f"{BASE}/api/auth/login"
ME = f"{BASE}/api/users/me"
results = []


def J(r):
    try:
        return r.json()
    except ValueError:
        print(f"\nServer je vratio odgovor koji nije JSON (HTTP {r.status_code}):\n{r.text[:300]}")
        print("\nVerovatni uzroci: baza je prazna (flask --app backend.run db upgrade, pa seed),"
              " baza nije podignuta (docker compose up -d) ili server radi sa starim kodom.")
        sys.exit(2)


def check(name, cond, info=""):
    cond = bool(cond)
    results.append(cond)
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"   <- {info}" if not cond else ""))


def login(email, password=PASSWORD, **kw):
    return requests.post(LOGIN, json={"email": email, "password": password}, timeout=10, **kw)


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


try:
    requests.get(f"{BASE}/api/health", timeout=5).raise_for_status()
except requests.RequestException as exc:
    sys.exit(f"Server nije dostupan na {BASE}: {exc}\nPokreni ga sa: python -m backend.run")

# 1. Prijava seed korisnika
tokens = {}
for role in ("admin", "author", "angler"):
    r = login(f"{role}@fishing.local")
    j = J(r)
    check(f"1. prijava {role}@fishing.local -> 200", r.status_code == 200, r.text)
    check(f"1a. {role}: odgovor ima token, Bearer i korisnika sa ulogom {role}",
          j.get("access_token") and j.get("token_type") == "Bearer" and j.get("user", {}).get("role") == role, j)
    check(f"1b. {role}: u odgovoru nema lozinke ni heša",
          "password" not in j.get("user", {}) and "password_hash" not in j.get("user", {}), j)
    tokens[role] = j.get("access_token")

# 2. Token radi na /api/users/me
r = requests.get(ME, headers=bearer(tokens["author"]), timeout=10)
j = J(r)
check("2. GET /api/users/me sa tokenom -> 200", r.status_code == 200, r.text)
check("2a. vraća istog korisnika (author)", j.get("email") == "author@fishing.local" and j.get("role") == "author", j)
check("2b. bez lozinke i heša", "password_hash" not in j, j)

# 3. Pogrešni kredencijali
r1 = login("author@fishing.local", "pogresna-lozinka")
r2 = login(f"nema.takvog.{int(time.time())}@fishing.local")  # nov imejl pri svakom pokretanju (blokada posle 3 neuspeha)
check("3. pogrešna lozinka -> 401", r1.status_code == 401 and "error" in J(r1), r1.text)
check("3a. nepoznat imejl -> 401", r2.status_code == 401 and "error" in J(r2), r2.text)
check("3b. ista poruka u oba slučaja (ne otkriva koji imejl postoji)", J(r1) == J(r2), (J(r1), J(r2)))
check("3c. lozinka razlikuje velika i mala slova", login("author@fishing.local", PASSWORD.swapcase()).status_code == 401)

# 4. Imejl se normalizuje
r = login("  AUTHOR@Fishing.LOCAL ")
check("4. imejl sa razmacima i velikim slovima -> 200", r.status_code == 200, r.text)

# 5. Validacija
r = requests.post(LOGIN, json={}, timeout=10)
check("5. prazno telo -> 400 sa greškama za oba polja", r.status_code == 400 and {"email", "password"} <= set(J(r).get("details", {})), r.text)
r = login("nije-imejl")
check("5a. neispravan imejl -> 400", r.status_code == 400 and "email" in J(r).get("details", {}), r.text)
r = requests.post(LOGIN, json={"email": "a@b.com", "password": "x", "role": "admin"}, timeout=10)
check("5b. nepoznato polje -> 400", r.status_code == 400, r.text)
r = requests.post(LOGIN, data="nije json", headers={"Content-Type": "application/json"}, timeout=10)
check("5c. neispravan JSON -> 400", r.status_code == 400 and "error" in J(r), r.text)
r = requests.get(LOGIN, timeout=10)
check("5d. GET na /login -> 405 sa {error}", r.status_code == 405 and "error" in J(r), r.text)

# 6. Zaštićene rute bez ispravnog tokena (format {"error": ...})
for name, headers in [("bez tokena", {}), ("neispravan token", bearer("ovo.nije.token")),
                      ("pogrešna šema", {"Authorization": f"Token {tokens['author']}"})]:
    r = requests.get(ME, headers=headers, timeout=10)
    check(f"6. /users/me {name} -> 401 sa {{error}}", r.status_code == 401 and "error" in J(r), r.text)

# 7. Rute ostalih članica (@jwt_required) rade sa novim tokenom i vraćaju {error} bez njega
r = requests.get(f"{BASE}/api/locations", headers=bearer(tokens["angler"]), timeout=10)
check("7. GET /api/locations sa tokenom -> 200", r.status_code == 200, r.text[:200])
r = requests.get(f"{BASE}/api/locations", timeout=10)
check("7a. GET /api/locations bez tokena -> 401 sa {error}", r.status_code == 401 and "error" in J(r), r.text)

print(f"\n{sum(results)}/{len(results)} prošlo")
sys.exit(0 if all(results) else 1)
