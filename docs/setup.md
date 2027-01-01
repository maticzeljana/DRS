# Podešavanje okruženja

[← README](../README.md) · [Deployment](deployment.md) · [Testiranje](testing.md)

## Preduslovi

Git, Docker sa Compose-om, Python 3.12, Node.js 22 i npm. Za samo Docker pokretanje dovoljni su Git i Docker: [brzo pokretanje](../README.md#brzo-pokretanje-docker).

## Lokalni razvoj

Sve komande se pokreću iz korena repozitorijuma, ako nije drugačije navedeno.

**1. Konfiguracija**

```bash
cp .env.example .env        # PowerShell: copy .env.example .env
```

Upisati `JWT_SECRET_KEY`, a po potrebi `CLOUDINARY_URL` i imejl promenljive.

**2. PostgreSQL i Redis**

```bash
docker compose -f compose.data.yaml up -d
```

**3. Backend**

```bash
python -m venv venv
source venv/bin/activate          # PowerShell: .\venv\Scripts\Activate.ps1
pip install -r backend/requirements-dev.txt
python -m flask --app backend.run db upgrade
python -m flask --app backend.run demo-data
python -m backend.run             # http://localhost:5000
```

**4. Email worker** (drugi terminal, isto virtuelno okruženje; potreban za imejl o zahtevu za ulogu)

```bash
python -m backend.worker.role_request_email_worker
```

**5. Frontend** (treći terminal)

```bash
cd frontend
npm ci
npm start                         # http://localhost:4200
```

**Provera:** dok sve radi, `python -m scripts.smoke.system` (posle `demo-data`).

## Docker Compose

`compose.yaml` uključuje `compose.data.yaml` i pokreće `db`, `redis`, `engine`, `worker` i `client`. Klijent je na portu 80, pa Compose sam postavlja `ALLOWED_ORIGINS=http://localhost`.

```bash
docker compose up -d --build
docker compose logs -f engine
docker compose down               # down -v briše i podatke
```

## Promenljive okruženja

`backend/bootstrap/config.py` učitava `.env`. Već postavljene promenljive sistema imaju prednost.

### Osnovne

| Promenljiva | Podrazumevano | Svrha |
|---|---|---|
| `DATABASE_URL` | obavezna | PostgreSQL |
| `REDIS_URL` | obavezna | Redis |
| `JWT_SECRET_KEY` | obavezna | potpis tokena, najmanje 32 znaka |
| `JWT_ACCESS_MINUTES` | 60 | trajanje tokena |
| `ALLOWED_ORIGINS` | `http://localhost:4200` | adrese klijenta, odvojene zarezom |
| `FLASK_DEBUG` | `false` | samo za lokalni razvoj |
| `LOGIN_MAX_ATTEMPTS` | 3 | neuspeha do blokade |
| `LOGIN_BLOCK_MINUTES` | 15 | trajanje blokade |
| `CACHE_TTL_SECONDS` | 300 | keš rang lista |
| `CLOUDINARY_URL` | prazno | slike |
| `SEED_PASSWORD` | `Test1234!` | lozinka seed naloga |
| `DEMO_EMAIL` | prazno | adrese demo naloga |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | `fishing`, `postgres`, `postgres` | PostgreSQL kontejner; moraju se slagati sa `DATABASE_URL` |

### Imejl

| Promenljiva | Podrazumevano u kodu | Svrha |
|---|---|---|
| `EMAIL_PROVIDER` | `smtp` | `smtp` ili `brevo` |
| `SMTP_HOST`, `SMTP_FROM` | prazno | obavezne za SMTP |
| `SMTP_USERNAME`, `SMTP_PASSWORD` | prazno | zadaju se zajedno |
| `SMTP_PORT` | 587, 465 ili 25 prema režimu | port |
| `SMTP_USE_TLS`, `SMTP_USE_SSL` | `true`, `false` | ne mogu oba biti `true` |
| `SMTP_TIMEOUT` | 10 | sekunde |
| `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`, `BREVO_SENDER_NAME` | prazno, prazno, `DRS Fishing` | Brevo |
| `EMAIL_REDIRECT_TO`, `EMAIL_REDIRECT_DOMAIN` | prazno, `fishing.local` | [preusmeravanje](integrations.md#preusmeravanje-test-adresa) |
| `RUN_EMAIL_WORKER` | `false` | worker uz Engine (`start.sh`) |

### Prognoza

| Promenljiva | Podrazumevano | Opseg |
|---|---|---|
| `WEATHER_API_URL` | Open-Meteo | adresa API-ja ili posrednika |
| `WEATHER_TIMEOUT_SECONDS` | 5 | 0.5–30 |
| `WEATHER_FORECAST_DAYS` | 5 | 3–5 |
| `WEATHER_CACHE_TTL_SECONDS` | 900 | 30–86400 |
| `WEATHER_LAST_GOOD_TTL_SECONDS` | 604800 | 3600–2592000 |
| `WEATHER_BREAKER_FAILURES` | 3 | 1–20 |
| `WEATHER_BREAKER_RESET_SECONDS` | 60 | 5–3600 |
| `WEATHER_SCORING_TIMEOUT_SECONDS` | 10 | 1–60 |

Vrednost van opsega se svodi na granicu.

### Klijent

| Promenljiva | Svrha |
|---|---|
| `API_URL` | adresa API-ja, npr. `http://localhost:5000/api` |
| `SOCKET_URL` | opciono; prazno znači isti server kao API |

## Česti problemi

| Simptom | Uzrok i rešenje |
|---|---|
| Migracije nisu pronađene | komanda nije pokrenuta iz korena repozitorijuma |
| `ModuleNotFoundError: backend` | pokrenuti iz korena, kao `python -m ...` |
| `python -m backend.run` prijavljuje Werkzeug `RuntimeError` bez terminala | u skriptama koristiti `python -m flask --app backend.run run` |
| Port 5432, 6379, 5000 ili 80 je zauzet | ugasiti lokalni servis ili drugi Compose projekat |
| `blocked by CORS policy` | adresa iz browsera nije u `ALLOWED_ORIGINS` |
| Slanje slike vraća `502` | `CLOUDINARY_URL` nedostaje ili je neispravan |
| Imejl o zahtevu ne stiže | worker nije pokrenut; proveriti `role_request_emails.status` i `last_error` |
| Imejl o komentaru ne stiže | SMTP podešavanja; log Engine-a |
| `429` pri prijavi | blokada posle 3 neuspeha, sačekati |
| `gunicorn` ne radi na Windows-u | `start.sh` je za Linux i Docker; lokalno koristiti `python -m backend.run` |
