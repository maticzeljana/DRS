# Rang liste i profil autora

[← README](../../README.md) · [API](../api.md#rang-liste-autori-prognoza)

## Komponente

| Deo | Fajlovi |
|---|---|
| Frontend | `features/rankings` (`/popular`), `features/authors/author-profile` |
| API | `api/rankings`, `api/authors` |
| Servisi | `popular_location_service.py`, `author_ranking_service.py`, `author_profile_service.py` |
| Keš | `infra/redis/cache.py` |

## Pravila

| Lista | Računanje |
|---|---|
| Popularne lokacije | samo one sa bar jednom ocenom ili dodavanjem u omiljene; redosled: prosečna ocena (bez ocene na kraju), pa broj omiljenih |
| Top autori | prosek **prosečnih ocena** ocenjenih lokacija; izjednačene razdvaja broj ocenjenih lokacija |
| Profil autora | broj lokacija, prosečna ocena istom formulom, najteži ulov na njegovim lokacijama, spisak lokacija |

Prosek proseka znači da svaka lokacija vredi jednako: lokacija sa mnogo ocena ne nadjačava ostale. Primer: lokacije sa prosekom 5 (deset ocena) i 3 (jedna ocena) daju autoru 4.

## Keš

```mermaid
flowchart LR
    Q[GET lista] --> V[verzija prostora] --> H{ključ postoji?}
    H -- da --> C[iz Redis-a]
    H -- ne --> D[upit u bazu] --> W[upis sa TTL] --> C
    M[izmena podataka] -->|INCR verzije| V
```

Keš se poništava posle commit-a: dodavanje, izmena, brisanje i slika lokacije; ocena; omiljene; izmena profila; brisanje korisnika; učitavanje demo podataka. Stari ključevi nestaju kada im istekne TTL (`CACHE_TTL_SECONDS`).

PDF izveštaj čita top autore direktno iz baze, bez keša.
