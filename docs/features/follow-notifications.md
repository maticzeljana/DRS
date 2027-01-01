# Praćenje lokacija i obaveštenja

[← README](../../README.md) · [API](../api.md#websocket-socketio)

## Svrha

Korisnik prati lokaciju i odmah saznaje za nov ulov na njoj.

## Komponente

| Deo | Fajlovi |
|---|---|
| Frontend | `features/locations/follow-button`, `core/realtime.service.ts`, `core/notifications` |
| Backend | `follow_service.py`, `follower_notification_service.py`, `api/websocket`, `infra/websocket` |
| Tabela | `follows` |

## Tok

```mermaid
sequenceDiagram
    participant P as Pratilac
    participant E as Engine
    participant U as Ribolovac
    P->>E: Socket.IO connect (token)
    E->>E: provera tokena, soba user:{id}
    P->>E: PUT /locations/{id}/follow
    U->>E: POST /locations/{id}/catches
    E->>E: upis ulova (commit)
    E-->>P: new_catch
```

## Pravila

- Konekcija bez ispravnog, neopozvanog tokena se odbija.
- Onaj ko unese ulov ne dobija obaveštenje o njemu.
- Praćenje i prekid praćenja mogu da se ponove bez greške.
- Obaveštenje se šalje samo za nov ulov, ne za izmenu.

## Ograničenja

Obaveštenja se ne čuvaju: korisnik koji nije povezan ih ne dobija naknadno, i nema istorije.
