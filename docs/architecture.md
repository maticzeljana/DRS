# Arhitektura

[← README](../README.md)

## Pregled

Sistem čine tri dela koja mogu da rade na odvojenim računarima:

| Deo | Sadržaj | Port |
|---|---|---|
| **Client** | Angular aplikacija (nginx ili Vercel) | 80 |
| **Engine** | Flask REST API i Socket.IO, po potrebi i email worker | 5000 |
| **Podaci** | PostgreSQL i Redis | 5432, 6379 |

Klijent nikada ne pristupa bazi, Redis-u ni spoljnim uslugama direktno. Sve ide preko Engine-a.

## Slojevi backenda

| Sloj | Folder | Odgovornost | Šta ne radi |
|---|---|---|---|
| API | `backend/api` | rute, validacija ulaza, oblik odgovora, HTTP statusi | poslovna pravila |
| Servisi | `backend/services` | poslovna pravila i transakcije | čitanje HTTP zahteva |
| Domen | `backend/domain` | uloge, težina, statusi, greške | pristup bazi |
| Infrastruktura | `backend/infra` | modeli, Redis, JWT, slike, imejl, prognoza, PDF, WebSocket | HTTP rute |
| Worker | `backend/worker` | kod koji radi u posebnom procesu | |
| Bootstrap | `backend/bootstrap` | `create_app()`, konfiguracija, ekstenzije | |

```mermaid
flowchart TD
    A[api: rute i šeme] --> S[services]
    S --> D[domain]
    S --> I[infra]
    I --> DB[(PostgreSQL)]
    I --> R[(Redis)]
    I --> X[spoljne usluge]
    I -. pokreće proces .-> W[worker]
```

Servisi bacaju domenske greške (`NotFoundError`, `ConflictError`...), a API sloj ih na jednom mestu prevodi u HTTP statuse. Ulovi, komentari i prognoza čitaju tabelu `locations` SQL upitom umesto preko modela, da bi moduli različitih autorki bili nezavisni.

## Organizacija frontenda

`core/` drži ono što postoji jednom (autentifikacija, interceptor, guard-ovi, layout, WebSocket), `features/` stranice i servise po oblastima, a `shared/` male pomoćne funkcije. Detalji: [frontend](frontend.md).

## Komunikacija i tok podataka

```mermaid
sequenceDiagram
    participant C as Klijent
    participant A as API
    participant S as Servis
    participant R as Redis
    participant D as PostgreSQL
    C->>A: zahtev + Authorization: Bearer JWT
    A->>R: da li je token opozvan?
    A->>S: validirani podaci
    S->>D: upit ili izmena
    S->>R: keš ili poništavanje keša
    S-->>A: rezultat ili domenska greška
    A-->>C: JSON
```

- **REST** za sve operacije, JSON, a `multipart/form-data` za slike.
- **Socket.IO** samo od servera ka klijentu: novi ulov na praćenoj lokaciji i nov zahtev za ulogu (administratorima).
- **Redis** deli kratkotrajno stanje: keš, blokadu prijave, opozvane tokene, circuit breaker, status imejl poslova.

## Odvojeni procesi

Zahtev profesora je upotreba `multiprocessing`. Svuda se koristi režim `spawn`, koji radi isto na Windows-u i Linux-u.

| Posao | Kako | Zašto |
|---|---|---|
| Imejl o komentaru | nov proces po poruci | odgovor ne čeka SMTP |
| Ocena prognoze | jedan proces koji ostaje spreman | računanje van web procesa |
| PDF izveštaj | proces po izveštaju, najviše jedan istovremeno, limit 60 s | štedi memoriju i može da se prekine |
| Imejl o zahtevu za ulogu | stalni worker koji čita tabelu iz baze | ponovni pokušaji i trajnost |

## Arhitektonske odluke

| Odluka | Razlog |
|---|---|
| Uloga se čita iz baze, ne iz JWT-a | odobrenje zahteva važi odmah, bez nove prijave |
| Outbox tabela za imejl o ulozi | poruka se upisuje u istoj transakciji kao odluka, pa se ne gubi ako slanje ne uspe |
| Keš sa verzijama | poništavanje je jedan `INCR`, bez traženja i brisanja ključeva |
| Sopstveni keš, circuit breaker i formula ocene | zahtev predmeta |
| Adresa API-ja se čita iz `config.json` pri pokretanju | ista slika ili build radi na bilo kom računaru |
| Aplikacija radi i kada usluge zakažu | pad prognoze ne ruši stranicu lokacije. Bez Redis-a prijava i prijavljeni zahtevi vraćaju `503`, jer se blokada i crna lista tokena ne mogu proveriti |
| Jedan Gunicorn worker sa nitima | Socket.IO sobe se drže u memoriji procesa, nema reda poruka između više procesa |

Posledica poslednje odluke: Engine se ne može horizontalno skalirati bez dodavanja message queue-a za Socket.IO.

## Trajanje tokena i TTL vrednosti

| Vrednost | Podrazumevano | Obrazloženje |
|---|---|---|
| JWT | 60 min | korisnik se ne prijavljuje često, a ukraden token ne važi dugo; odjava ga opoziva odmah |
| Blokada prijave | 3 pokušaja, 15 min | primer iz specifikacije; usporava pogađanje lozinke |
| Keš rang lista | 5 min | izmene ga poništavaju odmah, a TTL je osigurač ako poništavanje ne uspe i briše stare verzije |
| Sveža prognoza | 15 min | prognoza se sporo menja, a poziva API-ja ima mnogo manje |
| Poslednja uspešna prognoza | 7 dana | premošćava duži prekid; prikazuje se sa upozorenjem, a posle više dana deo datuma može biti u prošlosti |
| Circuit breaker | 3 greške, 60 s | brzo prestaje čekanje na nedostupan API, a oporavak se proverava svakog minuta |
| Status imejl posla | 24 h | dovoljno za proveru, bez gomilanja ključeva |

Sve osim statusa imejl posla menja se [promenljivama okruženja](setup.md#promenljive-okruženja).

## Pojmovi

| Pojam | Značenje |
|---|---|
| JWT | potpisan token koji klijent šalje uz svaki zahtev |
| TTL | vreme posle kog zapis u Redis-u sam nestaje |
| Circuit breaker | posle niza grešaka neko vreme se ne zove spoljna usluga |
| Outbox | tabela poruka koje čekaju da ih worker pošalje |
