# Administracija

[← README](../../README.md) · [API](../api.md#administracija) · [Zahtevi za ulogu](role-requests.md)

## Komponente

| Deo | Fajlovi |
|---|---|
| Frontend | `features/admin`: `users`, `statistics`, `report`, `role-requests` |
| API | `api/admin` |
| Servisi | `admin_user_service.py`, `statistics_service.py`, `report_service.py` |
| Proces | `infra/reports/process.py`, `worker/report_worker.py`, `infra/reports/pdf.py` |

## Korisnici

Administrator vidi sve naloge i može da obriše bilo koji osim sopstvenog. Brisanje je trajno i kaskadno (vidi [bazu](../database.md#ograničenja-i-integritet)), poništava keš rang lista i prekida WebSocket sesije obrisanog korisnika. Klijent pre toga traži potvrdu.

## Statistika

Broj korisnika (autori i ribolovci, bez administratora), autora, ribolovaca i lokacija.

## PDF izveštaj

Sadrži top 5 autora po prosečnoj oceni, najčešće ulovljenu vrstu i ukupan broj zabeleženih ulova (nazivi se porede bez razlike u velikim slovima i razmacima; kod izjednačenja navode se sve).

```mermaid
sequenceDiagram
    participant A as Admin
    participant E as Engine
    participant P as Proces za PDF
    A->>E: GET /admin/report
    E->>E: prikupi podatke iz baze
    E->>P: spawn, podaci
    P-->>E: PDF bajtovi
    E-->>A: application/pdf, no-store
```

Istovremeno se pravi samo jedan izveštaj; drugi zahtev i prekoračenje od 60 s daju `503`. Font DejaVu je uz kod, pa se č, ć, š, ž i đ prikazuju na svakom sistemu.
