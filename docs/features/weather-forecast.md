# Prognoza za ribolov

[← README](../../README.md) · [Spoljne usluge](../integrations.md#open-meteo)

## Svrha

Uz svaku lokaciju prikazuje se prognoza za 3 do 5 dana, sa ocenom uslova 0–100 i preporukom.

## Komponente

| Deo | Fajlovi |
|---|---|
| Frontend | `features/locations/weather-panel` |
| API | `api/weather`: `GET /api/locations/{id}/weather` |
| Servis | `weather_service.py` |
| Infrastruktura | `infra/weather`: `open_meteo.py`, `cache.py`, `circuit_breaker.py`, `scoring.py`, `config.py` |

## Tok

```mermaid
flowchart TD
    A[zahtev] --> B{svež keš?}
    B -- da --> OK[prognoza]
    B -- ne --> C{breaker dozvoljava?}
    C -- da --> D[Open-Meteo]
    D -- uspeh --> E[ocena u posebnom procesu]
    E --> F[upis u svež i poslednji uspešan keš] --> OK
    D -- greška --> G
    C -- ne --> G{postoji poslednja uspešna?}
    G -- da --> S[prognoza, stale = true]
    G -- ne --> N[available = false]
```

Koordinate se u ključu keša zaokružuju na dve decimale (oko 1 km), pa bliske lokacije dele prognozu.

## Circuit breaker

```mermaid
stateDiagram-v2
    [*] --> closed
    closed --> open: 3 uzastopne greške
    open --> half_open: prošlo 60 s
    half_open --> closed: proba uspela
    half_open --> open: proba pala
```

Greška je istek vremena, mrežna greška, status različit od 200 (i `429`) ili neupotrebljiv odgovor. U stanju `half_open` probu dobija tačno jedan zahtev.

## Ocena

`ocena = 40% temperatura + 35% vetar + 25% stabilnost pritiska`

| Deo | 100 poena | 0 poena |
|---|---|---|
| Temperatura (prosek 06–20 h) | 12–22 °C | −2 °C i niže, 32 °C i više |
| Vetar (prosek 06–20 h) | do 8 km/h | 35 km/h i više |
| Pritisak (veće od dnevnog raspona i promene prema prethodnom danu) | do 2 hPa | 10 hPa i više |

Između granica vrednost se menja linearno. Kategorije: 0–39 `nepovoljni`, 40–69 `umereni`, 70–100 `povoljni`. Preporuka navodi najslabiji od tri dela. Ako poseban proces ne odgovori za `WEATHER_SCORING_TIMEOUT_SECONDS`, ocena se računa u web procesu.

### Obrazloženje formule

| Izbor | Razlog |
|---|---|
| Temperatura ima najveću težinu (40%) | od nje najviše zavisi aktivnost ribe; temperatura vazduha služi kao približna zamena za temperaturu vode |
| Vetar (35%) | jak vetar direktno otežava zabacivanje i praćenje plovka |
| Pritisak (25%) | utiče posredno, pa ima najmanju težinu; važna je stabilnost, ne sama vrednost |
| Prosek od 06 do 20 h | ribolov je uglavnom tokom dana |
| Linearni prelazi | ocena se ne menja skokovito na granicama, a račun se lako proverava ručno |

Pragovi su pojednostavljena procena izabrana za ovaj projekat, a ne naučni model.

## Odgovor rute

Za postojeću lokaciju odgovor je uvek `200`, i kada prognoza ne radi.

```json
{
  "location_id": 1,
  "location_name": "Dunav kod Banatske Palanke",
  "latitude": 44.8167,
  "longitude": 21.3333,
  "available": true,
  "stale": false,
  "message": null,
  "fetched_at": "2026-12-24T18:30:05+00:00",
  "source": "Open-Meteo",
  "units": { "temperature": "°C", "wind_speed": "km/h", "wind_direction": "°", "pressure": "hPa" },
  "days": [
    {
      "date": "2026-12-28",
      "temperature": { "min": 2.1, "max": 5.7, "avg": 4.1 },
      "wind": { "speed_avg": 3.8, "speed_max": 9.0, "direction_deg": 302, "direction_label": "SZ" },
      "pressure": { "avg": 1025.9, "min": 1023.9, "max": 1027.3, "change": 2.6 },
      "score": 73,
      "category": "povoljni",
      "category_label": "Povoljni uslovi",
      "recommendation": "Uslovi su povoljni, ali voda je hladna, pa je riba manje aktivna.",
      "components": { "temperature": 44, "wind": 100, "pressure": 83 }
    }
  ]
}
```

| Situacija | `available` | `stale` | `message` |
|---|---|---|---|
| sveža prognoza | `true` | `false` | `null` |
| API ne radi, postoji ranija | `true` | `true` | upozorenje da podaci možda nisu ažurni |
| API ne radi, nema ranije | `false` | `false` | prognoza trenutno nije dostupna, `days` je prazan |

Opsezi podešavanja i podrazumevane vrednosti: [setup](../setup.md#promenljive-okruženja). Problem sa `429` na javnom hostingu: [deployment](../deployment.md#prognoza-u-produkciji).
