# Testiranje

[← README](../README.md) · [Podešavanje](setup.md)

| Vrsta | Alat | Mesto | Šta treba |
|---|---|---|---|
| Backend unit | pytest, fakeredis | `tests/backend/unit` | samo Python zavisnosti |
| Backend integracioni | pytest | `tests/backend/integration` | PostgreSQL |
| WebSocket uživo | pytest, python-socketio | `test_websocket_live.py` | pokrenut Engine, Redis, seed |
| Frontend | Jasmine, Karma | `*.spec.ts` uz kod | Chrome |
| Smoke | Python skripte | `scripts/smoke` | pokrenut sistem |

Komande se pokreću iz korena repozitorijuma.

## Backend

```bash
pip install -r backend/requirements-dev.txt
python -m pytest tests/backend/unit
```

Integracioni testovi koriste posebnu bazu koja **mora da se zove `fishing_test`**. Testovi menjaju njen sadržaj, zato ne koristiti razvojnu bazu.

```bash
docker compose -f compose.data.yaml up -d
docker compose -f compose.data.yaml exec db createdb -U postgres fishing_test
DRS_TEST_POSTGRES_URL=postgresql+psycopg://postgres:postgres@localhost:5432/fishing_test \
  python -m pytest tests/backend
```

```powershell
$env:DRS_TEST_POSTGRES_URL = "postgresql+psycopg://postgres:postgres@localhost:5432/fishing_test"
python -m pytest tests/backend
```

Bez te promenljive integracioni testovi se preskaču. Testovi uživo se pokreću dok Engine radi:

```bash
DRS_INTEGRATION_TESTS=1 python -m pytest tests/backend/integration/test_websocket_live.py
```

## Frontend

```bash
cd frontend
npm ci
npm test -- --watch=false --browsers=ChromeHeadless
```

## Smoke provere

| Modul (`python -m scripts.smoke.<ime>`) | Provera | Potrebno |
|---|---|---|
| `system` | prijava, glavne rute, PDF, odjava, WebSocket, klijent | Engine, klijent, `demo-data` |
| `login`, `register`, `password` | tokovi naloga | Engine, seed; `password` i Redis |
| `redis` | blokada prijave | Engine, Redis |
| `cache` | keš i poništavanje | Redis |

## Važni scenariji koje testovi pokrivaju

- blokada prijave, odjava i opozvani tokeni;
- dozvole po ulozi i vlasništvu;
- istovremene administratorske odluke i jedan zahtev na čekanju;
- circuit breaker, keš i formula ocene (uz snimljen odgovor Open-Meteo-a);
- obaveštenja pratiocima i WebSocket autentifikacija;
- ponovni pokušaji email worker-a.

## CI

`.github/workflows/ci.yaml` se pokreće na svaki `push` i `pull_request`:

1. **backend:** migracije, `db check`, svi backend testovi;
2. **frontend:** build i testovi;
3. **end-to-end:** posle prva dva, podiže Engine i klijent sa demo podacima i proverava ceo sistem.
