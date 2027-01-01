# Frontend

[← README](../README.md) · [Arhitektura](architecture.md) · [API](api.md)

Angular 20 sa standalone komponentama i odloženim (lazy) učitavanjem stranica. Stilovi su sopstveni CSS, fontovi Inter i Cormorant Garamond.

## Struktura (`frontend/src`)

```text
main.ts              učita config.json, pa pokrene aplikaciju
runtime-config.ts    čitanje adrese API-ja i socketa
app/
├── core/            auth.service, auth.interceptor, guards, layout,
│                    realtime.service, notifications, stranice 403 i 404
├── features/        admin, auth, authors, catches, comments,
│                    locations, profile, rankings, role-requests
└── shared/          poruke grešaka, provera slike i teksta
```

## Rute

| Putanja | Stranica | Pristup |
|---|---|---|
| `/auth/login`, `/auth/register` | prijava, registracija | samo neprijavljeni |
| `/locations` (početna) | lista lokacija | prijavljeni |
| `/locations/:id` | detalji, ocena, praćenje, prognoza, ulovi, komentari | prijavljeni |
| `/locations/new`, `/locations/:id/edit` | forma lokacije | autor |
| `/locations/favorites` | omiljene | prijavljeni |
| `/popular` | popularne lokacije i top autori | prijavljeni |
| `/authors/:id` | profil autora | prijavljeni |
| `/catches/mine`, `/catches/new/:locationId`, `/catches/:id/edit` | dnevnik ulova | prijavljeni |
| `/role-requests` | zahtev za ulogu autora | prijavljeni (podnosi ribolovac) |
| `/admin/role-requests`, `/admin/users`, `/admin/statistics`, `/admin/report` | administracija | admin |
| `/profile` | profil i lozinka | prijavljeni |
| `/forbidden`, `**` | 403 i 404 | prijavljeni |

Guard-ovi (`authGuard`, `guestGuard`, `roleGuard`, `adminGuard`) služe samo za navigaciju. Stvarna zaštita je na serveru.

## Stanje

Nema posebne biblioteke za stanje. Koriste se Angular signali u servisima i komponentama.

- `AuthService` drži trenutnog korisnika; token je u `localStorage` pod ključem `token`.
- Pri pokretanju se, ako token postoji, učitava `GET /api/users/me`.
- `RealtimeService` otvara socket kada postoji korisnik i zatvara ga pri odjavi, a sam se ponovo povezuje.

## Komunikacija sa serverom

`authInterceptor` dodaje token samo zahtevima ka sopstvenom API-ju. Na `401` briše sesiju i vodi na prijavu sa `returnUrl`. Poruka greške se uzima iz polja `error` odgovora.

## Ključne korisničke funkcije

- Forme imaju iste provere kao server (`register.validators.ts`, `shared/`).
- Posle blokade prijave prikazuje se odbrojavanje.
- Obaveštenja o ulovu: najviše 5 istovremeno, nestaju posle 8 sekundi.
- Panel prognoze ima stanja učitavanja, nedostupnosti i zastarelih podataka, sa ponovnim pokušajem.
- Stavke menija zavise od uloge; administratorske su u padajućem meniju.

## Konfiguracija adrese

`config.json` sadrži `apiUrl` i opciono `socketUrl`. Ako fajl ne postoji ili je neispravan, ostaju vrednosti iz `environment.ts` (`http://localhost:5000`). Kako nastaje u Docker-u i na Vercel-u: [deployment](deployment.md).

```bash
cd frontend
npm ci
npm start        # http://localhost:4200
npm run build    # dist/frontend/browser
```
