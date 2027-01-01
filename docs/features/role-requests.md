# Zahtev za ulogu autora

[← README](../../README.md) · [API](../api.md#zahtevi-za-ulogu-autora)

## Svrha

Ribolovac traži ulogu autora, a administrator odlučuje. O odluci stiže imejl.

## Komponente

| Deo | Fajlovi |
|---|---|
| Frontend | `features/role-requests`, `features/admin/role-requests` |
| API | `api/role_requests`, `api/admin` |
| Servis | `role_request_service.py` |
| Worker | `worker/role_request_email_worker.py` |
| Tabele | `role_requests`, `role_request_emails` |

## Tok

```mermaid
sequenceDiagram
    participant R as Ribolovac
    participant E as Engine
    participant D as Baza
    participant A as Administrator
    participant W as Worker
    R->>E: POST /role-requests
    E->>D: zahtev (pending)
    E-->>A: role_request:new (Socket.IO)
    A->>E: approve ili reject
    E->>D: status, uloga i imejl u istoj transakciji
    W->>D: uzima poruku (FOR UPDATE SKIP LOCKED)
    W->>W: šalje imejl, beleži ishod
```

## Pravila

- Zahtev podnosi samo ribolovac, i to najviše jedan na čekanju (provera u servisu i indeks u bazi).
- Posle odbijanja može da se podnese nov zahtev.
- Odbijanje traži razlog (1–2000 znakova), koji ulazi u imejl.
- Redovi se zaključavaju pri odluci, pa dva administratora ne mogu da obrade isti zahtev (`409`).
- Neuspešno slanje se ponavlja do 5 puta; posle toga status je `failed`.
- Lista kod administratora se sama osvežava na nov zahtev i posle ponovnog povezivanja.
