"""Proba registracije. Pokreće se dok backend radi.

    python scripts/smoke_register.py
    python scripts/smoke_register.py http://localhost:5000

Test korisnici imaju imejl smoke.<id>.<n>@example.com; brisanje posle testa:
    DELETE FROM users WHERE email LIKE 'smoke.%@example.com';
"""
import sys
import time

import requests

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5000").rstrip("/")
URL = f"{BASE}/api/auth/register"
RUN = int(time.time())
_counter = 0
results = []


def email():
    global _counter
    _counter += 1
    return f"smoke.{RUN}.{_counter}@example.com"


def valid(**override):
    body = {
        "first_name": "Željana",
        "last_name": "Đurđević",
        "email": email(),
        "password": "Lozinka123",
        "birth_date": "1999-05-17",
        "gender": "female",
        "country": "Srbija",
        "street": "Njegoševa",
        "street_number": "12a",
    }
    body.update(override)
    return {k: v for k, v in body.items() if v is not None}


def check(name, cond, info=""):
    cond = bool(cond)
    results.append(cond)
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"   <- {info}" if not cond else ""))


def post(body=None, **kw):
    return requests.post(URL, json=body, timeout=10, **kw)


# 1. Uspešna registracija
body = valid()
r = post(body)
j = r.json()
check("1. validna registracija -> 201", r.status_code == 201, r.text)
check("1a. uloga je angler", j.get("role") == "angler", j)
check("1b. odgovor nema lozinku ni heš", "password" not in j and "password_hash" not in j, j)
check("1c. ima id i created_at", isinstance(j.get("id"), int) and j.get("created_at"), j)
check("1d. dijakritici sačuvani", j.get("first_name") == "Željana" and j.get("last_name") == "Đurđević", j)

# 2. Duplikat imejla
r = post(valid(email=body["email"]))
check("2. isti imejl -> 409", r.status_code == 409 and "error" in r.json(), r.text)
r = post(valid(email=body["email"].upper()))
check("2a. isti imejl velikim slovima -> 409", r.status_code == 409, r.text)

# 3. Normalizacija imejla
r = post(valid(email=f"  SMOKE.{RUN}.NORM@Example.COM  "))
check("3. imejl se trimuje i pretvara u mala slova",
      r.status_code == 201 and r.json().get("email") == f"smoke.{RUN}.norm@example.com", r.text)

# 4. Uloga se ne prima od klijenta
r = post(valid(role="admin"))
check("4. role u zahtevu -> 400", r.status_code == 400 and "role" in r.json().get("details", {}), r.text)
r = post(valid(foo="bar"))
check("4a. nepoznato polje -> 400", r.status_code == 400, r.text)

# 5. Obavezna polja
r = post({})
d = r.json().get("details", {})
required = {"first_name", "last_name", "email", "password", "birth_date", "gender",
            "country", "street", "street_number"}
check("5. prazan objekat -> 400 sa greškom za svako polje", r.status_code == 400 and required <= set(d), r.text)
for field in required:
    r = post(valid(**{field: None}))
    check(f"5a. bez polja {field} -> 400", r.status_code == 400 and field in r.json().get("details", {}), r.text)

# 6. Lozinka
for pwd, why in [("Ab1", "prekratka"), ("samoslova", "bez cifre"), ("12345678", "bez slova"), ("a1" * 70, "predugačka")]:
    r = post(valid(password=pwd))
    check(f"6. lozinka {why} -> 400", r.status_code == 400 and "password" in r.json().get("details", {}), r.text)

# 7. Ostala polja
cases = [
    ("email", "nije-imejl", "neispravan imejl"),
    ("gender", "xyz", "nepoznat pol"),
    ("birth_date", "2999-01-01", "datum u budućnosti"),
    ("birth_date", "17.05.1999", "pogrešan format datuma"),
    ("birth_date", "1800-01-01", "nerealan datum"),
    ("first_name", "A", "prekratko ime"),
    ("first_name", "Ana123", "ime sa ciframa"),
    ("last_name", "x" * 51, "predugo prezime"),
    ("country", "", "prazna država"),
    ("street_number", "9" * 21, "predug broj"),
    ("first_name", 123, "ime nije string"),
]
for field, value, why in cases:
    r = post(valid(**{field: value}))
    check(f"7. {why} -> 400", r.status_code == 400 and field in r.json().get("details", {}), r.text)

# 8. Loše telo zahteva
r = requests.post(URL, data="ovo nije json", headers={"Content-Type": "application/json"}, timeout=10)
check("8. neispravan JSON -> 400", r.status_code == 400 and "error" in r.json(), r.text)
r = requests.post(URL, json=[1, 2], timeout=10)
check("8a. JSON niz umesto objekta -> 400", r.status_code == 400, r.text)
r = requests.post(URL, data="a=b", timeout=10)
check("8b. forma umesto JSON-a -> 400", r.status_code == 400, r.text)

# 9. Format grešaka
r = requests.get(URL, timeout=10)
check("9. GET na /register -> 405 sa {error}", r.status_code == 405 and "error" in r.json(), r.text)
r = requests.get(f"{BASE}/api/nepostojeca", timeout=10)
check("9a. nepoznata ruta -> 404 sa {error}", r.status_code == 404 and "error" in r.json(), r.text)

print(f"\n{sum(results)}/{len(results)} prošlo")
sys.exit(0 if all(results) else 1)
