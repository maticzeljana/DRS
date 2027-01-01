# DRS: platforma za ribolovce

Web aplikacija za otkrivanje, ocenjivanje i deljenje ribolovnih lokacija, sa dnevnikom ulova, komentarima, prognozom uslova za ribolov i obaveštenjima u realnom vremenu. Projekat iz predmeta Distribuirani računarski sistemi, 2026/2027.

## Problem koji rešava

Podaci o dobrim mestima za pecanje (prilaz, oprema, ciljna riba, uslovi) obično su rasuti po forumima i privatnim porukama. Aplikacija ih skuplja na jednom mestu: autori objavljuju lokacije, ribolovci ih ocenjuju i beleže ulove, a uz svaku lokaciju stoji prognoza sa ocenom uslova.

## Glavne funkcionalnosti

| Oblast | Šta korisnik može | Dokument |
|---|---|---|
| Nalozi i profil | registracija, prijava, odjava, izmena profila, slike i lozinke | [auth-and-profile](docs/features/auth-and-profile.md) |
| Uloga autora | zahtev ribolovca, odobrenje ili odbijanje od strane administratora, imejl | [role-requests](docs/features/role-requests.md) |
| Lokacije | pregled, dodavanje i izmena (autor), ocene, omiljene | [locations](docs/features/locations.md) |
| Ulovi i komentari | dnevnik ulova, rekord lokacije, komentari sa slikom | [catches-and-comments](docs/features/catches-and-comments.md) |
| Praćenje | obaveštenje o novom ulovu na praćenoj lokaciji | [follow-notifications](docs/features/follow-notifications.md) |
| Prognoza | 3 do 5 dana, ocena uslova 0–100 | [weather-forecast](docs/features/weather-forecast.md) |
| Rang liste | popularne lokacije, top autori, profil autora | [rankings](docs/features/rankings.md) |
| Administracija | korisnici, statistika, PDF izveštaj | [admin](docs/features/admin.md) |

Uloge su `angler` (ribolovac, svaki nov nalog), `author` (dodaje i lokacije) i `admin`.

## Tehnologije

| Sloj | Tehnologije |
|---|---|
| Klijent | Angular 20, TypeScript, RxJS, socket.io-client |
| Server (Engine) | Python 3.12, Flask 3.1, Flask-SocketIO, SQLAlchemy 2, Alembic, marshmallow, Gunicorn |
| Podaci | PostgreSQL 16, Redis 7 |
| Spoljne usluge | Open-Meteo, Cloudinary, SMTP ili Brevo |
| Pokretanje | Docker, Docker Compose, Vercel (klijent) |
| Testovi | pytest, Jasmine i Karma, GitHub Actions |

## Arhitektura

```mermaid
flowchart LR
    B[Browser: Angular] -->|REST /api + JWT| E[Engine: Flask]
    B <-->|Socket.IO| E
    E --> DB[(PostgreSQL)]
    E --> R[(Redis)]
    W[Email worker] --> DB
    E --> OM[Open-Meteo]
    E --> CL[Cloudinary]
    E --> M[SMTP / Brevo]
    W --> M
```

```text
backend/     Flask: api → services → domain i infra, worker
frontend/    Angular: core, features, shared
db/          Alembic migracije
deploy/      compose i env fajlovi za tri računara
scripts/     smoke provere pokrenutog sistema
tests/       backend testovi (frontend testovi su uz komponente)
docs/        tehnička dokumentacija
```

Detalji: [arhitektura](docs/architecture.md).

## Brzo pokretanje (Docker)

Potrebni su Git i Docker sa Compose-om. Sve komande se pokreću iz korena repozitorijuma.

```bash
git clone https://github.com/maticzeljana/DRS.git
cd DRS
cp .env.example .env        # PowerShell: copy .env.example .env
```

U `.env` upisati `JWT_SECRET_KEY` (najmanje 32 znaka), zatim:

```bash
docker compose up -d --build
docker compose exec engine python -m flask --app backend.run demo-data
```

Klijent je na <http://localhost>, a API na <http://localhost:5000/api/health>.

| Demo nalog | Uloga |
|---|---|
| `admin@fishing.local` | admin |
| `author@fishing.local` | autor |
| `angler@fishing.local` | ribolovac |

Lozinka je vrednost `SEED_PASSWORD` (u `.env.example`: `Test1234!`). Ovi nalozi su samo za razvoj i prikaz.

Lokalni razvoj bez kontejnera za aplikaciju (preduslovi: Python 3.12, Node.js 22): [podešavanje okruženja](docs/setup.md).

## Promenljive okruženja

Najvažnije su navedene ovde, a sve sa podrazumevanim vrednostima su u [setup.md](docs/setup.md#promenljive-okruženja).

| Promenljiva | Svrha | Primer |
|---|---|---|
| `DATABASE_URL` | PostgreSQL | `postgresql+psycopg://postgres:postgres@localhost:5432/fishing` |
| `REDIS_URL` | Redis | `redis://localhost:6379/0` |
| `JWT_SECRET_KEY` | potpis tokena | `<nasumičnih 32+ znakova>` |
| `ALLOWED_ORIGINS` | adrese klijenta (CORS, Socket.IO) | `http://localhost:4200` |
| `CLOUDINARY_URL` | slike | `cloudinary://<key>:<secret>@<cloud>` |
| `EMAIL_PROVIDER` | `smtp` ili `brevo` | `smtp` |
| `SMTP_HOST`, `SMTP_FROM`, `SMTP_USERNAME`, `SMTP_PASSWORD` | slanje preko SMTP-a | `smtp.gmail.com` |
| `API_URL` | adresa Engine-a za klijenta | `http://localhost:5000/api` |

Fajl `.env` se ne komituje.

## Testiranje

```bash
pip install -r backend/requirements-dev.txt
python -m pytest tests/backend/unit       # bez PostgreSQL-a i Redis-a

cd frontend && npm ci && npm test -- --watch=false --browsers=ChromeHeadless
```

Integracioni testovi traže posebnu bazu `fishing_test`: [testiranje](docs/testing.md).

## Dokumentacija

| Dokument | Sadržaj |
|---|---|
| [Arhitektura](docs/architecture.md) | slojevi, komunikacija, tok podataka, odluke |
| [Backend](docs/backend.md) | moduli, validacija, greške, autorizacija, procesi |
| [API](docs/api.md) | sve rute, parametri, zahtevi i odgovori |
| [Frontend](docs/frontend.md) | struktura, rute, stanje, komunikacija sa serverom |
| [Baza i Redis](docs/database.md) | tabele, relacije, migracije, seed, Redis ključevi |
| [Spoljne usluge](docs/integrations.md) | Open-Meteo, Cloudinary, imejl |
| [Podešavanje okruženja](docs/setup.md) | lokalno pokretanje, promenljive, česti problemi |
| [Deployment](docs/deployment.md) | tri računara, Vercel, Render, prognoza u produkciji |
| [Testiranje](docs/testing.md) | vrste testova, pokretanje, CI |

## Tim

Tim 5: Željana Matić, Jovana Živanović, Antonija Mitić, Nikolina Todorović.

## Licenca

Uslovi korišćenja su u fajlu [LICENSE](LICENSE).
