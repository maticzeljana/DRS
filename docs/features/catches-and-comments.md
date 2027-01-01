# Dnevnik ulova i komentari

[← README](../../README.md) · [API](../api.md#ulovi-i-komentari)

## Svrha

Prijavljeni korisnici beleže ulove po lokaciji i ostavljaju komentare, uz opcionu sliku.
Ulov ili komentar može da ostavi svaki prijavljen korisnik, uključujući autora lokacije i ribolovca.

## Komponente

| Deo | Fajlovi |
|---|---|
| Frontend | `features/catches`: `catch-form`, `catch-list`, `my-catches`; `features/comments/comment-section` |
| API | `api/catches`, `api/comments` |
| Servisi | `catch_service.py`, `comment_service.py` |
| Tabele | `catches`, `comments` |

## Tok

```mermaid
flowchart TD
    A[zahtev] --> B[validacija polja]
    B --> C[provera lokacije ili vlasništva]
    C --> D{ima sliku?}
    D -- da --> E[Cloudinary]
    D -- ne --> F[upis u bazu]
    E --> F
    F -- ulov --> G[obaveštenje pratiocima]
    F -- komentar --> H[imejl autoru lokacije]
```

Provere idu pre slanja slike, da neuspešan zahtev ne bi ostavio sliku bez zapisa.

## Pravila

- Ulov može da zabeleži svaki prijavljen korisnik, uključujući autora lokacije i ribolovca.
- Komentar može da ostavi svaki prijavljen korisnik, uključujući autora lokacije i ribolovca.
- **Rekord lokacije** je najteža riba; kod iste težine raniji datum.
- Ulov vidi pojedinačno, menja i briše samo onaj ko ga je uneo.
- Komentar briše samo njegov autor. Izmena komentara ne postoji.
- Autor lokacije koji ostavi komentar na svojoj lokaciji takođe dobija imejl obaveštenje.
- Neuspeh imejla ne poništava komentar.

Povezano: [obaveštenja pratiocima](follow-notifications.md), [imejl](../integrations.md#imejl).
