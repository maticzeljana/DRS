# Baza podataka i Redis

[← README](../README.md) · [Podešavanje](setup.md)

PostgreSQL 16 preko SQLAlchemy 2 i `psycopg` drajvera. Modeli su u `backend/infra/persistence/models`, migracije u `db/migrations`.

## Dijagram

```mermaid
erDiagram
    users ||--o{ locations : "autor"
    users ||--o{ ratings : ""
    users ||--o{ favorites : ""
    users ||--o{ follows : ""
    users ||--o{ catches : ""
    users ||--o{ comments : ""
    users ||--o{ role_requests : ""
    locations ||--o{ ratings : ""
    locations ||--o{ favorites : ""
    locations ||--o{ follows : ""
    locations ||--o{ catches : ""
    locations ||--o{ comments : ""
    role_requests ||--o| role_request_emails : ""
```

## Tabele

| Tabela | Ključ | Kolone |
|---|---|---|
| `users` | `id` | `first_name, last_name, email (jedinstven), password_hash, birth_date, gender, country, street, street_number, role, image_url, created_at` |
| `locations` | `id` | `author_id, name, latitude, longitude, water_type, target_fish (JSON), season, time_of_day, duration, difficulty, anglers_count, equipment, technique, image_url, tags (JSON)` |
| `ratings` | (`user_id`, `location_id`) | `value` |
| `favorites` | (`user_id`, `location_id`) | |
| `follows` | (`user_id`, `location_id`) | `created_at` |
| `catches` | `id` | `user_id, location_id, species, weight_kg, length_cm, caught_on, image_url, created_at` |
| `comments` | `id` | `user_id, location_id, title, text, image_url, created_at` |
| `role_requests` | `id` | `user_id, status, reject_reason, created_at` |
| `role_request_emails` | `id` | `role_request_id (jedinstven), recipient, subject, body, status, attempts, last_error, next_attempt_at, created_at, sent_at` |

## Ograničenja i integritet

- Svi strani ključevi imaju `ON DELETE CASCADE`. Brisanjem autora brišu se njegove lokacije, a sa njima i tuđi ulovi, komentari i ocene na njima.
- `ratings.value` je između 1 i 5; koordinate su u dozvoljenom opsegu.
- Delimični jedinstveni indeks `uq_role_requests_pending_user_id`: najviše jedan zahtev na čekanju po korisniku.
- `role_request_emails.status` je `pending`, `sent` ili `failed`, a `attempts >= 0`.
- Uloga, status zahteva i težina proveravaju se i u modelu.

## Migracije

Pokreću se iz korena repozitorijuma (putanja `db/migrations` je relativna):

```bash
python -m flask --app backend.run db upgrade   # primena postojećih
python -m flask --app backend.run db check     # da li modeli odgovaraju migracijama
```

Novu migraciju pravi samo onaj ko menja model: `db migrate -m "opis"`, pa pregled fajla. Docker Engine i `start.sh` primenjuju migracije pri svakom startu.

## Početni podaci

| Komanda | Sadržaj |
|---|---|
| `python -m flask --app backend.run seed` | po jedan admin, autor i ribolovac; tri lokacije, ulovi, komentari, ocene, omiljene, praćenja; primer odbijenog i ponovljenog zahteva |
| `python -m flask --app backend.run demo-data` | sve iz `seed`, plus dodatni autori, ribolovci, lokacije i aktivnosti za prikaz |

Obe komande mogu da se pokrenu više puta bez duplikata. Lozinka je `SEED_PASSWORD`. Ako je zadat `DEMO_EMAIL`, dodatni demo korisnici dobijaju adrese oblika `ime+oznaka@domen`, inače `oznaka@fishing.local`.

## Redis

| Ključ | Svrha | Trajanje |
|---|---|---|
| `cache_version:{prostor}` | verzija keša (`top_authors`, `popular_locations`) | trajno |
| `cache:{prostor}:v{n}:limit={l}` | keširana lista | `CACHE_TTL_SECONDS` (300 s) |
| `login_fail:{imejl}`, `login_block:{imejl}` | brojač i blokada | `LOGIN_BLOCK_MINUTES` (15 min) |
| `jwt_blacklist:{jti}` | opozvan token | do isteka tokena |
| `weather:fresh:{lat}:{lon}` | sveža prognoza | 15 min |
| `weather:last:{lat}:{lon}` | poslednja uspešna prognoza | 7 dana |
| `breaker:open-meteo`, `breaker:open-meteo:trial` | stanje circuit breaker-a | stanje trajno, proba privremena |
| `email_job:{id}` | status imejla o komentaru | 24 h |
