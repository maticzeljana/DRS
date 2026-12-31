# Pokretanje na tri računara i Vercel

> Gotovi compose i env fajlovi za svaki računar: [`deploy/README.md`](../deploy/README.md).

Aplikacija se deli na tri računara u istoj mreži:

| Računar | Šta radi | Port |
|---|---|---|
| **A – Client** | Angular u nginx-u (Docker slika iz `frontend/Dockerfile`) | 80 |
| **B – Engine** | Flask API i Socket.IO (`backend/start.sh`) | 5000 |
| **C – Baza** | PostgreSQL i Redis (`compose.data.yaml`) | 5432, 6379 |

Primer adresa u uputstvu: A = `192.168.1.10`, B = `192.168.1.20`, C = `192.168.1.30`.
IP adresu računara vidiš sa `ipconfig` (Windows) ili `ip a` (Linux).

## Kako klijent zna gde je backend (bez novog build-a)

Klijent pri pokretanju prvo učita `/config.json`, pa tek onda pokreće aplikaciju:

```json
{ "apiUrl": "http://192.168.1.20:5000/api", "socketUrl": "http://192.168.1.20:5000" }
```

- U Docker-u ovaj fajl pravi skripta `frontend/docker/40-runtime-config.sh` pri **svakom startu**
  kontejnera, iz env promenljivih `API_URL` i `SOCKET_URL`. Ista slika radi na svakom računaru,
  promeni se samo env promenljiva i kontejner se restartuje.
- `SOCKET_URL` može da se izostavi: tada je socket na istom serveru kao API.
- Ako `config.json` ne postoji ili je neispravan, ostaju vrednosti iz `environment.ts`
  (`http://localhost:5000`), pa lokalni razvoj (`ng serve`) radi kao i pre.

## Računar C – baza i Redis

```bash
docker compose -f compose.data.yaml up -d
```

Firewall mora da pusti portove **5432** i **6379** (samo iz lokalne mreže).
Na Windows-u: *Windows Defender Firewall → Advanced settings → Inbound Rules → New Rule → Port*.

## Računar B – Engine

U `.env` (ili env promenljivama kontejnera) adrese pokazuju na računar C,
a CORS dozvoljava računar A:

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@192.168.1.30:5432/fishing
REDIS_URL=redis://192.168.1.30:6379/0
ALLOWED_ORIGINS=http://192.168.1.10
```

`ALLOWED_ORIGINS` važi i za HTTP zahteve i za Socket.IO. Više adresa se odvaja zarezom;
razmaci i `/` na kraju se sami uklanjaju. Port 80 se ne piše (`http://192.168.1.10`).
Pokretanje: `backend/start.sh` (migracije, pa server na portu 5000). Firewall pušta port **5000**.

## Računar A – Client

```bash
docker build -t drs-client ./frontend
docker run -d -p 80:80 -e API_URL=http://192.168.1.20:5000/api drs-client
```

U logu kontejnera (`docker logs <id>`) se vidi:
`runtime-config: apiUrl=http://192.168.1.20:5000/api socketUrl=(isti server kao API)`.
Za drugi backend nije potreban novi build, samo novi `docker run` sa drugim `API_URL`.

Provera: na bilo kom računaru u mreži otvori `http://192.168.1.10/config.json`, pa `http://192.168.1.10`
i prijavi se. U DevTools → Network zahtevi treba da idu na `192.168.1.20:5000`.

## Client na Vercel-u

U Vercel-u: *Add New → Project → Import* repozitorijuma, pa:

1. **Root Directory:** `frontend` (ostala podešavanja čita iz `frontend/vercel.json`).
2. **Environment Variables:** `API_URL` = javna adresa Engine-a, npr. `https://drs-engine.example.com/api`
   (po potrebi i `SOCKET_URL`).
3. **Deploy.**

Pre build-a `scripts/write-config.mjs` upiše `config.json` iz tih promenljivih. Promena adrese
na Vercel-u: izmeniš promenljivu i klikneš *Redeploy* (kod se ne menja).

`vercel.json` vraća `index.html` za sve rute (Angular ruter, osvežavanje stranice `/locations/1`
ne daje 404) i isključuje keširanje `config.json`.

Na Engine-u dodati Vercel adresu u CORS:
`ALLOWED_ORIGINS=http://192.168.1.10,https://IME-PROJEKTA.vercel.app`

> Vercel stranica je na **https**, pa i Engine mora biti dostupan preko **https**.
> Browser blokira zahteve sa https stranice na `http://192.168.x.x` (mixed content),
> pa za Vercel Engine mora imati javnu https adresu.

## Česte greške

| Simptom | Uzrok |
|---|---|
| U konzoli `blocked by CORS policy` | Adresa klijenta nije u `ALLOWED_ORIGINS` (ili je pogrešan port / http umesto https) |
| Zahtevi idu na `localhost:5000` | `API_URL` nije prosleđen kontejneru, pogledaj `/config.json` |
| `Mixed Content` na Vercel-u | Engine je na http, potreban je https |
| Engine ne može da se poveže na bazu | Firewall na računaru C ili pogrešna IP adresa u `DATABASE_URL` |
