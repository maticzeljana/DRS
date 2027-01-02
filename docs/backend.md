# Backend

[← README](../README.md) · [API rute](api.md) · [Arhitektura](architecture.md)

## Struktura

```text
backend/
├── api/<oblast>/        routes.py i schemas.py
├── api/errors.py        zajednička obrada grešaka
├── services/            poslovna logika
├── domain/              enum-i i domenske greške
├── infra/
│   ├── persistence/     models/ i seeds/
│   ├── redis/           klijent, keš, blokada prijave, opozvani tokeni
│   ├── security/        JWT zaštita ruta, heširanje lozinki
│   ├── weather/         Open-Meteo klijent, keš, circuit breaker, ocena
│   ├── email/           SMTP, Brevo, poslovi, preusmeravanje
│   ├── media/           Cloudinary
│   ├── reports/         PDF (ReportLab, font DejaVu)
│   └── websocket/       sobe i slanje događaja
├── worker/              PDF proces i email worker
├── bootstrap/           create_app, Config, ekstenzije
├── run.py               razvojni server (port 5000)
├── run_with_worker.py   Gunicorn i email worker zajedno
└── start.sh             migracije, pa Gunicorn (produkcija)
```

## Pokretanje aplikacije

`create_app()` učitava konfiguraciju, povezuje bazu, migracije, JWT, CORS i Socket.IO, registruje komande `seed` i `demo-data`, sve blueprint-ove pod prefiksom `/api` i WebSocket handler.

## Validacija

Ulaz proveravaju marshmallow šeme iz `api/<oblast>/schemas.py`. Tekstualnim poljima se uklanjaju razmaci pre provere dužine.

| Podatak | Pravila |
|---|---|
| Ime i prezime | 2–50 znakova; slova, razmak, apostrof, crtica |
| Imejl | ispravan oblik, do 120 znakova, pretvara se u mala slova |
| Lozinka | 8–128 znakova, bar jedno slovo i jedna cifra |
| Datum rođenja | nije u budućnosti, ne stariji od 120 godina |
| Pol | `male`, `female`, `other` |
| Ocena lokacije | ceo broj 1–5 |
| Koordinate | brojevi, −90..90 i −180..180 |
| Težina i dužina ulova | veće od 0, najviše 500 kg i 1000 cm |
| Datum ulova | nije u budućnosti (dozvoljen je jedan dan razlike zbog vremenskih zona) |
| Slika | JPEG, PNG ili WEBP, do 5 MB, proverava se sadržaj fajla |

Id iz URL-a veći od PostgreSQL `INTEGER` tretira se kao nepostojeći, da ne bi izazvao grešku baze.

## Greške

Svaka greška je JSON `{"error": "poruka"}`. Greške validacije dodaju `details`:

```json
{ "error": "Neispravni podaci.", "details": { "email": ["Neispravan imejl."] } }
```

| Status | Kada |
|---|---|
| 400 | neispravni podaci, slika ili parametar `limit` |
| 401 | nema tokena, neispravan, istekao ili opozvan; pogrešni podaci za prijavu |
| 403 | uloga ili vlasništvo ne dozvoljavaju akciju |
| 404 | resurs ne postoji |
| 405 | pogrešna HTTP metoda |
| 409 | sukob (zauzet imejl, zahtev već obrađen, brisanje sopstvenog naloga) |
| 429 | privremena blokada; odgovor ima `retry_after` i zaglavlje `Retry-After` |
| 502 | slanje slike na Cloudinary nije uspelo |
| 503 | potrebna usluga trenutno nije dostupna (Redis auth-state, odjava, PDF izveštaj) |

## Autentifikacija i autorizacija

- Lozinke se čuvaju kao heš (`werkzeug.security`).
- Token sadrži samo id korisnika; važi `JWT_ACCESS_MINUTES` (podrazumevano 60).
- `@jwt_required()` i `@login_required` traže prijavu, `@role_required(UserRole.ADMIN)` i ulogu iz baze.
- Vlasništvo (svoja lokacija, ulov, komentar) proveravaju servisi.
- Opozvani tokeni (odjava, promena lozinke) drže se u Redis-u do isteka.

## Ponašanje kada Redis nije dostupan

| Funkcija | Posledica |
|---|---|
| Keš rang lista i prognoze | preskače se, podaci se čitaju iz izvora |
| Circuit breaker | propušta pozive |
| Blokada prijave | prijava vraća `503`, jer se stanje blokade ne može proveriti ili zapisati |
| Provera opozvanih tokena (REST) | zahtev vraća `503`, jer se crna lista tokena ne može proveriti |
| Provera opozvanih tokena (WebSocket) | konekcija se odbija |
| Odjava | 503 |

Pošto svaki prijavljeni zahtev proverava crnu listu tokena, bez Redis-a ti zahtevi dobijaju `503` pre nego što stignu do keša. Rezervni put keša i breaker-a zato ne čini aplikaciju upotrebljivom za prijavljene korisnike; to je svesna odluka u korist bezbednosti.

## Logovanje

Koristi se standardni `logging`. Neuspeh imejla, prognoze ili Redis-a beleži se u log, bez prekida korisničke akcije.
