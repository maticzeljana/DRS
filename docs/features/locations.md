# Lokacije, ocene i omiljene

[← README](../../README.md) · [API](../api.md#lokacije)

## Svrha

Autori objavljuju ribolovne lokacije, a svi prijavljeni ih pregledaju, ocenjuju i čuvaju.

## Komponente

| Deo | Fajlovi |
|---|---|
| Frontend | `features/locations`: `location-list`, `location-card`, `location-detail`, `location-form`, `location-rating`, `favorite-locations` |
| API | `api/locations` |
| Servisi | `location_service.py`, `rating_service.py` |
| Tabele | `locations`, `ratings`, `favorites` |
| Spoljno | Cloudinary |

## Tok dodavanja

Forma prvo šalje podatke (`POST /locations`), pa tek onda sliku (`PUT /locations/{id}/image`). Ako slanje slike ne uspe, lokacija ostaje sačuvana bez nje i korisnik dobija poruku.

## Pravila

- Lokaciju dodaje samo autor, a menja i briše samo njen autor.
- Polje `equipment` je slobodan tekst za opremu i mamce. Nema zasebnog polja `bait`, pa mamci treba da budu navedeni u istom tekstu, npr. `Spining štap, vobleri`.
- Autor ne može da oceni sopstvenu lokaciju.
- Jedan korisnik ima jednu ocenu po lokaciji; nova vrednost menja staru.
- Prosek ocena se zaokružuje na dve decimale; bez ocena je `null`.
- Statistika za celu listu računa se sa nekoliko zbirnih upita, ne po lokaciji.
- Brisanje lokacije briše i njene ulove, komentare, ocene, omiljene i praćenja.
- Svaka izmena koja utiče na rang liste poništava njihov [keš](rankings.md#keš).
