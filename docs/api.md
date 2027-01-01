# API

[← README](../README.md) · [Backend](backend.md)

Osnovna adresa: `http://<engine>:5000/api`. Osim `/health`, `/auth/register` i `/auth/login`, sve rute traže zaglavlje `Authorization: Bearer <token>`. Format grešaka i statusi: [backend](backend.md#greške). Liste se vraćaju cele, nema paginacije.

## Objekti

**User**: `id, first_name, last_name, email, birth_date, gender, country, street, street_number, role, image_url, created_at`

**Location**: `id, author_id, author_name, name, latitude, longitude, water_type, target_fish[], season, time_of_day, duration, difficulty, anglers_count, equipment, technique, image_url, tags[], average_rating, ratings_count, favorites_count, my_rating, is_favorite`

**Catch**: `id, user_id, location_id, species, weight_kg, length_cm, caught_on, image_url, created_at`

**Comment**: `id, user_id, author_name, location_id, title, text, image_url, created_at`

**RoleRequest**: `id, user_id, status (pending|approved|rejected), reject_reason, created_at`

## Opšte, nalozi i profil

| Metoda i ruta | Telo zahteva | Odgovor |
|---|---|---|
| `GET /health` | | `200 {"status":"ok"}` |
| `POST /auth/register` | `first_name, last_name, email, password, birth_date, gender, country, street, street_number` | `201` User; `409` zauzet imejl |
| `POST /auth/login` | `email, password` | `200 {access_token, token_type, user}`; `401`; `429`; `503` |
| `POST /auth/logout` | | `200 {message}`; `503` |
| `GET /users/me` | | User |
| `PUT /users/me` | sva polja profila kao pri registraciji, bez lozinke | User; `409` |
| `PUT /users/me/image` | multipart, polje `image` | User |
| `DELETE /users/me/image` | | User |
| `PUT /users/me/password` | `current_password, new_password` | `200 {message, access_token, token_type}`; `400`; `429`; `503` |

Nepoznato polje u telu registracije, prijave, profila i lozinke daje `400`.

Ako Redis auth-state nije dostupan, prijava, promena lozinke i REST zahtev sa JWT-om mogu vratiti `503`. Zaštićeni REST zahtev ne prolazi bez uspešne provere crne liste tokena.

```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"angler@fishing.local","password":"Test1234!"}'
```

## Zahtevi za ulogu autora

| Metoda i ruta | Uloga | Telo | Odgovor |
|---|---|---|---|
| `POST /role-requests` | angler | | `201` RoleRequest; `403`; `409` već postoji zahtev na čekanju |
| `GET /role-requests/me` | prijavljen | | poslednji zahtev ili `null` |
| `GET /admin/role-requests` | admin | | zahtevi na čekanju, sa `first_name, last_name, email` |
| `POST /admin/role-requests/{request_id}/approve` | admin | | RoleRequest; `404`; `409` |
| `POST /admin/role-requests/{request_id}/reject` | admin | `reject_reason` (1–2000) | RoleRequest; `400`; `404`; `409` |

## Administracija

| Metoda i ruta | Uloga | Odgovor |
|---|---|---|
| `GET /admin/users` | admin | `[{id, first_name, last_name, email, role}]` |
| `DELETE /admin/users/{user_id}` | admin | `204`; `404`; `409` sopstveni nalog |
| `GET /admin/statistics` | admin | `{users, authors, anglers, locations}` |
| `GET /admin/report` | admin | PDF (`izvestaj.pdf`); `503` |

## Lokacije

| Metoda i ruta | Ko | Telo | Odgovor |
|---|---|---|---|
| `GET /locations` | prijavljen | | `[Location]`, najnovije prve |
| `GET /locations/{location_id}` | prijavljen | | Location; `404` |
| `POST /locations` | autor | polja ispod | `201` Location; `403` |
| `PUT /locations/{location_id}` | autor te lokacije | sva polja | Location; `403`; `404` |
| `DELETE /locations/{location_id}` | autor te lokacije | | `204` |
| `PUT /locations/{location_id}/image` | autor te lokacije | multipart, `image` | Location |
| `PUT /locations/{location_id}/rating` | svako osim autora lokacije | `{"value": 1..5}` | Location |
| `DELETE /locations/{location_id}/rating` | prijavljen | | Location |
| `PUT /locations/{location_id}/favorite` | prijavljen | | Location |
| `DELETE /locations/{location_id}/favorite` | prijavljen | | Location |
| `GET /favorites` | prijavljen | | `[Location]` |
| `PUT /locations/{location_id}/follow` | prijavljen | | `{"following": true}` |
| `DELETE /locations/{location_id}/follow` | prijavljen | | `{"following": false}` |
| `GET /locations/{location_id}/follow` | prijavljen | | `{"following": bool}` |

Telo za dodavanje i izmenu:

```json
{
  "name": "Srebrno jezero",
  "latitude": 44.7667,
  "longitude": 21.5167,
  "water_type": "jezero",
  "target_fish": ["smuđ", "štuka"],
  "season": "jesen",
  "time_of_day": "zora",
  "duration": "5-7 sati",
  "difficulty": "advanced",
  "anglers_count": 2,
  "equipment": "Spining štap, vobleri",
  "technique": "Spining uz ivicu trske.",
  "tags": ["potrebna dozvola"]
}
```

`difficulty`: `beginner`, `intermediate`, `advanced`. `tags`: `noćni ribolov`, `besplatno`, `pogodno za decu`, `potrebna dozvola`.

`equipment` je slobodan tekst za opremu i mamce. Nema zasebnog polja za mamce, pa se oni navode u istom tekstu, npr. `Spining štap, vobleri`.

## Ulovi i komentari

Telo može biti JSON ili, uz sliku, `multipart/form-data` sa fajlom u polju `image`.

| Metoda i ruta | Ko | Telo | Odgovor |
|---|---|---|---|
| `GET /locations/{location_id}/catches` | prijavljen | | `{items: [Catch], record: Catch\|null}` |
| `POST /locations/{location_id}/catches` | prijavljen | `species, weight_kg, length_cm, caught_on` | `201` Catch |
| `GET /catches/mine` | prijavljen | | `[Catch]` |
| `GET /catches/{catch_id}` | vlasnik | | Catch; `403`; `404` |
| `PUT /catches/{catch_id}` | vlasnik | sva polja | Catch |
| `DELETE /catches/{catch_id}` | vlasnik | | `204` |
| `GET /locations/{location_id}/comments` | prijavljen | | `[Comment]` |
| `POST /locations/{location_id}/comments` | prijavljen | `title` (2–120), `text` (1–2000) | `201` Comment |
| `DELETE /comments/{comment_id}` | vlasnik | | `204`; `403`; `404` |

## Rang liste, autori, prognoza

| Metoda i ruta | Parametri | Odgovor |
|---|---|---|
| `GET /locations/popular` | `limit` 1–50, podrazumevano 10 | `[{id, name, water_type, image_url, author_id, author_name, average_rating, ratings_count, favorites_count}]` |
| `GET /authors/top` | `limit` 1–50, podrazumevano 5 | `[{author_id, first_name, last_name, average_rating, rated_locations}]` |
| `GET /authors/{author_id}` | | `{id, first_name, last_name, country, image_url, joined_at, locations_count, average_rating, biggest_catch, locations}`; `404` ako korisnik nije autor |
| `GET /locations/{location_id}/weather` | | [prognoza](features/weather-forecast.md#odgovor-rute); `404` samo za nepostojeću lokaciju |

## WebSocket (Socket.IO)

Povezivanje na adresu Engine-a (bez `/api`) sa `auth: { token: "<JWT>" }`. Klijent ne šalje događaje.

| Događaj | Prima | Podaci |
|---|---|---|
| `new_catch` | pratioci lokacije osim onog ko je uneo ulov | `catch_id, location_id, location_name, species, weight_kg, length_cm, message` |
| `role_request:new` | administratori | `id` |
