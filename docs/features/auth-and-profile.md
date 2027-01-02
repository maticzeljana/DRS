# Nalozi i profil

[← README](../../README.md) · [API](../api.md#opšte-nalozi-i-profil)

## Svrha

Registracija, prijava, odjava i upravljanje sopstvenim profilom.

## Komponente

| Deo | Fajlovi |
|---|---|
| Frontend | `features/auth/login`, `features/auth/register`, `features/profile` |
| API | `api/auth`, `api/users` |
| Servisi | `auth_service.py`, `user_service.py` |
| Redis | `login_attempts.py`, `token_blocklist.py` |

## Tok prijave

```mermaid
flowchart TD
    A[POST /auth/login] --> B[atomski: provera blokade i brojanje pokušaja]
    B --> C{blokiran ili više od 3 pokušaja?}
    C -- da --> X[429 sa retry_after]
    C -- ne --> D{lozinka ispravna?}
    D -- da --> E[briše brojač, izdaje JWT]
    D -- ne --> F{3. pokušaj?}
    F -- da --> G[blokada 15 min, 429]
    F -- ne --> H[401]
```

## Pravila

- Nov nalog uvek ima ulogu `angler`.
- Prijava vraća istu poruku za nepostojeći imejl i pogrešnu lozinku, uz uporedivo vreme odgovora.
- Pokušaj se računa pre provere lozinke (Redis `MULTI`/`EXEC`), pa ni istovremeni zahtevi ne mogu proveriti više od dozvoljenog broja lozinki.
- Blokada važi po imejlu, i za prijavu i za proveru trenutne lozinke. Broj pokušaja i trajanje: `LOGIN_MAX_ATTEMPTS`, `LOGIN_BLOCK_MINUTES`.
- Promena lozinke opoziva trenutni token i vraća nov. Nova lozinka mora da se razlikuje od stare.
- Pogrešna trenutna lozinka daje `400`, ne `401`, da klijent ne bi odjavio korisnika.
- Ako Redis auth-state nije dostupan, prijava i promena lozinke vraćaju `503`. Neuspešna prijava se ne nastavlja bez proverene blokade, a stari token se ne menja bez uspešno zapisane crne liste.
- REST JWT zahtev pri nedostupnoj crnoj listi tokena vraća `503`, umesto da odjavljen token prođe.

## Ograničenja

- Posle promene lozinke druge sesije (drugi uređaj) važe do isteka svog tokena.
- Nema verifikacije imejla ni obnavljanja zaboravljene lozinke.
