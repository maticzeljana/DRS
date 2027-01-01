# Deployment

[← README](../README.md) · [Podešavanje](setup.md) · [Arhitektura](architecture.md)

## Tri računara u lokalnoj mreži

| Računar | Compose fajl | Env fajl | Servisi | Portovi |
|---|---|---|---|---|
| **A** Client | `deploy/compose.frontend.yaml` | `deploy/frontend.env` | client | 80 |
| **B** Engine | `deploy/compose.backend.yaml` | `deploy/backend.env` | engine, worker | 5000 |
| **C** Baza | `deploy/compose.db.yaml` | `deploy/db.env` | db, redis | 5432, 6379 |

Primer adresa: A = `192.168.1.10`, B = `192.168.1.20`, C = `192.168.1.30` (provera: `ipconfig` ili `ip a`). Na sva tri računara treba Docker i svež `main`. Redosled je **C, B, A**, a komande se pokreću iz korena repozitorijuma. Stvarni `*.env` fajlovi su u `.gitignore`.

### C: baza i Redis

```powershell
copy deploy\db.env.example deploy\db.env
notepad deploy\db.env        # obe lozinke, samo slova i brojevi
docker compose --env-file deploy/db.env -f deploy/compose.db.yaml up -d
New-NetFirewallRule -DisplayName "DRS baza" -Direction Inbound -Protocol TCP -LocalPort 5432,6379 -RemoteAddress LocalSubnet -Action Allow
```

Lozinka baze se upisuje samo pri prvom pravljenju volumena. Nova lozinka traži `down -v`, što **briše podatke**.

### B: Engine i worker

```powershell
copy deploy\backend.env.example deploy\backend.env
notepad deploy\backend.env   # IP računara C i A, lozinke iz db.env, ključevi
docker compose --env-file deploy/backend.env -f deploy/compose.backend.yaml up -d --build
New-NetFirewallRule -DisplayName "DRS engine" -Direction Inbound -Protocol TCP -LocalPort 5000 -RemoteAddress LocalSubnet -Action Allow
docker compose --env-file deploy/backend.env -f deploy/compose.backend.yaml exec engine python -m flask --app backend.run demo-data
```

`depends_on` ne važi između računara: ako baza nije dostupna, Engine se gasi i Docker ga ponovo pokreće.

### A: Client

```powershell
copy deploy\frontend.env.example deploy\frontend.env
notepad deploy\frontend.env  # IP računara B
docker compose --env-file deploy/frontend.env -f deploy/compose.frontend.yaml up -d --build
New-NetFirewallRule -DisplayName "DRS client" -Direction Inbound -Protocol TCP -LocalPort 80 -RemoteAddress LocalSubnet -Action Allow
```

Firewall komande se pokreću u PowerShell-u kao administrator. Provera sa bilo kog računara:

```bash
python -m scripts.smoke.system --api http://192.168.1.20:5000 --client http://192.168.1.10
```

Za probu na jednom računaru pokrenuti sva tri fajla i upisati IPv4 adresu tog računara (ne `localhost`, jer je to u kontejneru sam kontejner).

## Stvarno deployovan live projekat

Deployment je urađen:

- Angular klijent: <https://drs-ruddy.vercel.app/auth/login?returnUrl=%2Flocations>
- Render Engine: <https://drs-7ydg.onrender.com>

Javni `https://drs-ruddy.vercel.app/config.json` vraća:

```json
{
  "apiUrl": "https://drs-7ydg.onrender.com/api",
  "socketUrl": "https://drs-7ydg.onrender.com"
}
```

To potvrđuje da Vercel klijent REST zahteve šalje na Render Engine, a Socket.IO konekciju otvara prema istom Render serveru.

## Kako klijent zna gde je Engine

Klijent pri pokretanju čita `/config.json`:

- **Docker:** `frontend/docker/40-runtime-config.sh` pravi fajl iz `API_URL` i `SOCKET_URL` pri svakom startu kontejnera. Nova adresa ne traži nov build.
- **Vercel:** `frontend/scripts/write-config.mjs` upisuje fajl pre build-a. Posle izmene promenljive potreban je *Redeploy*.

## Client na Vercel-u

1. *Add New → Project → Import* repozitorijuma.
2. **Root Directory:** `frontend` (ostalo se čita iz `vercel.json`).
3. Environment Variables: `API_URL=https://<engine>/api`, po potrebi `SOCKET_URL`.
4. Deploy, pa adresu klijenta dodati u `ALLOWED_ORIGINS` na Engine-u (bez `/` na kraju).

`vercel.json` vraća `index.html` za sve rute i ne kešira `config.json`. Vercel je na HTTPS-u, pa i Engine mora imati javnu HTTPS adresu (inače *mixed content*).

## Engine na javnom hostingu (Render)

Repozitorijum nema Render konfiguracioni fajl; servis se podešava u Render-u:

| Podešavanje | Vrednost |
|---|---|
| Tip | Web Service, Docker |
| Dockerfile / context | `backend/Dockerfile` / koren repozitorijuma |
| Health check | `/api/health` |
| `DATABASE_URL` | upravljani PostgreSQL, oblik `postgresql+psycopg://...` (po potrebi `?sslmode=require`) |
| `REDIS_URL` | upravljani Redis, `redis://` ili `rediss://` |
| Ostalo | `JWT_SECRET_KEY`, `ALLOWED_ORIGINS`, `CLOUDINARY_URL`, imejl promenljive |
| `RUN_EMAIL_WORKER` | `true` (worker radi u istom servisu) |

`start.sh` koristi `PORT` koji zada hosting, primenjuje migracije i pokreće Gunicorn. Demo podaci mogu da se učitaju sa lokalnog računara, tako što se `DATABASE_URL` i `REDIS_URL` privremeno postave na udaljene pa pokrene `demo-data`.

## Prognoza u produkciji

### Problem

Open-Meteo broji zahteve besplatnog pristupa po IP adresi i aplikaciji. Njegovi [uslovi korišćenja](https://open-meteo.com/en/terms) upozoravaju da se na hostingu kao što su Render i Vercel limit može potrošiti ranije, jer izlazne adrese deli više aplikacija. Tada API vraća `429`, iako je naša aplikacija poslala mali broj zahteva.

U aplikaciji se to vidi kao zastarela ili nedostupna prognoza, a u logu Engine-a stoji `Open-Meteo je vratio status 429.`

Deo opterećenja već smanjuju keš po koordinatama i circuit breaker, ali oni ne pomažu ako su limit potrošile tuđe aplikacije.

### Predloženo rešenje: posrednik na Cloudflare Workers

```mermaid
flowchart LR
    subgraph Sa posrednikom
    E2[Engine na Render-u] --> W[Cloudflare Worker] --> O2[Open-Meteo]
    end
    subgraph Sada
    E1[Engine na Render-u] --> O1[Open-Meteo]
    end
```

Isti uslovi preporučuju Cloudflare Workers, jer se tu limit primenjuje po Cloudflare korisniku.

> **Status:** kod Worker-a nije deo repozitorijuma i rešenje nije provereno u radu ovog projekta. Aplikacija ga podržava bez izmene koda, preko `WEATHER_API_URL`. Nije zagarantovano da uklanja `429`, jer zavisi od pravila Open-Meteo-a.

Primer Worker-a (prosleđuje samo prognozu i traži tajni deo putanje, da ga drugi ne bi koristili):

```js
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const allowed = `/${env.PROXY_SECRET}/v1/forecast`;
    if (!env.PROXY_SECRET || request.method !== 'GET' || url.pathname !== allowed) {
      return new Response('Not found', { status: 404 });
    }
    return fetch('https://api.open-meteo.com/v1/forecast' + url.search);
  },
};
```

Postavljanje:

1. Na Cloudflare nalogu napraviti Worker sa ovim kodom.
2. U njegovim podešavanjima dodati tajnu `PROXY_SECRET` (dug nasumičan niz slova i brojeva).
3. Na Render-u postaviti `WEATHER_API_URL=https://<worker>.<nalog>.workers.dev/<PROXY_SECRET>/v1/forecast` i ponovo pokrenuti servis.
4. Otvoriti lokaciju i u logu proveriti da nema `429`. Ako je breaker otvoren, sačekati `WEATHER_BREAKER_RESET_SECONDS`.

Povratak na direktan pristup: obrisati `WEATHER_API_URL`.

## Česte greške

| Simptom | Uzrok |
|---|---|
| Engine se stalno restartuje | pogrešna IP adresa ili lozinka, ili firewall na računaru C |
| CORS greška | `ALLOWED_ORIGINS` nije tačno adresa iz browsera (port, http/https) |
| Zahtevi idu na `localhost:5000` | `API_URL` nije prosleđen; proveriti `/config.json` |
| Računari se ne vide | mreža blokira uređaje međusobno (čest slučaj na javnom Wi-Fi-ju); koristiti ruter ili hotspot |
| Posle promene IP adrese | izmeniti env fajlove i ponoviti `up -d` |
