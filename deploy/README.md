# Tri računara sa Docker-om

| Računar | Compose fajl | Env fajl | Servisi | Portovi |
|---|---|---|---|---|
| **A** Client | `compose.frontend.yaml` | `frontend.env` | client | 80 |
| **B** Engine | `compose.backend.yaml` | `backend.env` | engine, worker | 5000 |
| **C** Baza | `compose.db.yaml` | `db.env` | db, redis | 5432, 6379 |

Primer adresa: A = `192.168.1.10`, B = `192.168.1.20`, C = `192.168.1.30`.

## Kako radi
- Browser učitava Client sa računara A, pa šalje zahteve direktno Engine-u na B (`API_URL`).
- Engine i worker se povezuju na bazu i Redis na C (`DATABASE_URL`, `REDIS_URL`).
- Baza i Redis imaju lozinke. Stvarni `*.env` fajlovi su u `.gitignore`.
- `depends_on` ne važi između računara: ako baza nije dostupna, Engine se gasi i Docker ga ponovo pokreće.
- Root `compose.yaml` (sve na jednom računaru) ostaje nepromenjen.

## Priprema (sva tri računara)
1. Instaliran i pokrenut Docker Desktop, `git pull` na `main`.
2. Sve komande se pokreću iz korena repozitorijuma.

## Redosled pokretanja: C, pa B, pa A

### C: baza i Redis
```powershell
copy deploy\db.env.example deploy\db.env
notepad deploy\db.env        # zadati obe lozinke, samo slova i brojevi
docker compose --env-file deploy/db.env -f deploy/compose.db.yaml up -d
```
Firewall (PowerShell kao administrator):
```powershell
New-NetFirewallRule -DisplayName "DRS baza" -Direction Inbound -Protocol TCP -LocalPort 5432,6379 -RemoteAddress LocalSubnet -Action Allow
```
Lozinka baze se upisuje samo pri prvom pravljenju volumena. Za novu lozinku: `down -v` (**briše podatke**), pa `up -d`.

### B: Engine i worker
```powershell
copy deploy\backend.env.example deploy\backend.env
notepad deploy\backend.env   # IP računara C, lozinke iz db.env, IP računara A, ključevi
docker compose --env-file deploy/backend.env -f deploy/compose.backend.yaml up -d --build
New-NetFirewallRule -DisplayName "DRS engine" -Direction Inbound -Protocol TCP -LocalPort 5000 -RemoteAddress LocalSubnet -Action Allow
```
Seed (jednom):
```powershell
docker compose --env-file deploy/backend.env -f deploy/compose.backend.yaml exec -e SEED_PASSWORD=Test1234! engine python -m flask --app backend.run seed
```

### A: Client
```powershell
copy deploy\frontend.env.example deploy\frontend.env
notepad deploy\frontend.env  # IP računara B
docker compose --env-file deploy/frontend.env -f deploy/compose.frontend.yaml up -d --build
New-NetFirewallRule -DisplayName "DRS client" -Direction Inbound -Protocol TCP -LocalPort 80 -RemoteAddress LocalSubnet -Action Allow
```

## Ako nešto ne radi
- **Engine se stalno restartuje:** pogrešna IP adresa ili lozinka, ili firewall na C.
- **CORS greška:** `ALLOWED_ORIGINS` mora biti tačno adresa iz browsera. Ako `CLIENT_PORT` nije 80, dodati i port.
- **Računari se ne vide:** mreža (npr. fakultetski Wi-Fi) može da blokira uređaje međusobno. Koristite ruter ili hotspot.
- **Port je zauzet:** ugasite root `compose.yaml` (`docker compose down`) ili lokalni Postgres.
- **Posle promene IP adrese:** izmeniti env fajlove i ponoviti `up -d` (bez novog build-a).

## Proba na jednom računaru
Pokrenite sva tri fajla redom, a umesto svih IP adresa upišite IPv4 adresu tog računara (ne `localhost`, jer je u kontejneru to sam kontejner). Client tada otvorite preko te adrese, da bi se poklapala sa `ALLOWED_ORIGINS`.
