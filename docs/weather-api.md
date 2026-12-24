# Prognoza za ribolov: `GET /api/locations/{id}/weather`

Vlasnica: Antonija. Koristi je weather panel (Nikolina) na stranici lokacije.

- Zahteva prijavu (JWT), kao i ostale rute lokacije.
- **404** samo ako lokacija ne postoji: `{"error": "Lokacija ne postoji."}`.
- Za postojeću lokaciju odgovor je **uvek 200**, i kada prognoza ne radi.
  Tada su `available` / `stale` / `message` popunjeni, pa ostatak stranice radi normalno.

## Odgovor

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

| Polje | Značenje |
|---|---|
| `available` | `false` kada nema nikakve prognoze (API ne radi, a keš je prazan); tada je `days` prazna lista |
| `stale` | `true` kada je prikazana poslednja uspešna prognoza jer API trenutno ne radi |
| `message` | tekst za korisnika kada `stale` ili kada `available` nije `true`, inače `null` |
| `fetched_at` | kada je prognoza preuzeta sa API-ja (UTC, ISO 8601) |
| `days` | 3 do 5 dana (`WEATHER_FORECAST_DAYS`), datumi po lokalnom vremenu lokacije |
| `temperature.avg` | prosek od 06 do 20 h (time se računa ocena) |
| `wind.speed_avg` | prosečna brzina vetra od 06 do 20 h; `speed_max` je dnevni maksimum |
| `wind.direction_label` | S, SI, I, JI, J, JZ, Z, SZ |
| `pressure.change` | promena dnevnog proseka u odnosu na prethodni dan (prvi dan 0) |
| `score` | ocena 0 do 100 |
| `category` | `nepovoljni` (0–39), `umereni` (40–69), `povoljni` (70–100) |
| `components` | delovi ocene 0–100: temperatura, vetar, stabilnost pritiska |

## Dve poruke o nedostupnosti

| Situacija | `available` | `stale` | `message` |
|---|---|---|---|
| API ne radi, postoji ranija prognoza | `true` | `true` | „Prognoza trenutno ne može da se osveži. Prikazana je poslednja uspešno preuzeta prognoza, pa podaci možda nisu ažurni.“ |
| API ne radi, nema ranije prognoze | `false` | `false` | „Prognoza trenutno nije dostupna. Pokušajte ponovo kasnije.“ |

Panel treba da prikaže `message` kada nije `null`, a dane kada je `available` tačno.

## Ocena (formula koju je potvrdio profesor)

`ocena = 40% temperatura + 35% brzina vetra + 25% stabilnost pritiska`

- temperatura: 12–22 °C = 100, linearno do 0 na −2 °C i na 32 °C;
- vetar: do 8 km/h = 100, linearno do 0 na 35 km/h;
- pritisak: nestabilnost = veće od dnevnog raspona i promene u odnosu na prethodni dan;
  do 2 hPa = 100, linearno do 0 na 10 hPa.

Ocena se računa u zasebnom procesu (`multiprocessing`, spawn).

## Kako radi iza rute

1. **Svež keš** po koordinatama (Redis, `WEATHER_CACHE_TTL_SECONDS`, podrazumevano 15 min): ako postoji, API se ne zove.
2. **Circuit breaker** (stanje u Redis-u, `breaker:open-meteo`): posle `WEATHER_BREAKER_FAILURES` uzastopnih grešaka
   otvara se na `WEATHER_BREAKER_RESET_SECONDS`; zatim propušta jedan probni poziv (half-open).
3. **Open-Meteo** sa timeout-om `WEATHER_TIMEOUT_SECONDS`.
4. Uspeh: ocena u zasebnom procesu, upis u svež keš i u **poslednji uspešan** (`WEATHER_LAST_GOOD_TTL_SECONDS`, 7 dana).
5. Neuspeh: poslednji uspešan (`stale: true`) ili `available: false`.
