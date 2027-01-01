# Spoljne usluge

[← README](../README.md) · [Podešavanje](setup.md#promenljive-okruženja)

| Usluga | Za šta | Ako ne radi |
|---|---|---|
| Open-Meteo | vremenska prognoza | poslednja uspešna ili poruka da nije dostupna |
| Cloudinary | slike profila, lokacija, ulova i komentara | `502` pri slanju slike; ostalo radi |
| SMTP ili Brevo | imejl obaveštenja | akcija uspeva, imejl se ne isporučuje |

## Open-Meteo

HTTP `GET` na `WEATHER_API_URL` (podrazumevano `https://api.open-meteo.com/v1/forecast`), bez ključa. Traže se satni podaci (temperatura, vetar, pritisak) i dnevni ekstremi, sa `timezone=auto`. Tok, keš i circuit breaker: [prognoza](features/weather-forecast.md). Ograničenja po IP adresi u produkciji: [deployment](deployment.md#prognoza-u-produkciji). Besplatan pristup je za nekomercijalnu upotrebu, uz navođenje izvora ([uslovi](https://open-meteo.com/en/terms)).

## Cloudinary

Podešava se jednom promenljivom `CLOUDINARY_URL=cloudinary://<API_KEY>:<API_SECRET>@<CLOUD_NAME>`. Engine proverava fajl (veličina, format, sadržaj), šalje ga u folder `fishing/<oblast>` i u bazu upisuje `https` adresu. Stare slike se pri zameni ili brisanju zapisa ne uklanjaju sa Cloudinary-ja.

## Imejl

`EMAIL_PROVIDER` bira način slanja:

- `smtp`: `SMTP_*` promenljive, STARTTLS (587) ili SSL (465). Za Gmail je potrebna *app password*.
- `brevo`: HTTP API (`BREVO_API_KEY`, `BREVO_SENDER_EMAIL`, `BREVO_SENDER_NAME`). Koristan je na hostingu koji blokira SMTP portove.

| Poruka | Primalac | Put | Ponovni pokušaj |
|---|---|---|---|
| Nov komentar | autor lokacije, uključujući autorov sopstveni komentar | nov proces odmah | nema |
| Zahtev odobren ili odbijen | podnosilac | outbox tabela i worker | do 5 pokušaja, razmaci 1, 2, 4 i 8 min |

Slanje o ulozi radi samo ako je worker pokrenut: servis `worker` u Compose-u, `RUN_EMAIL_WORKER=true` uz `start.sh`, ili ručno `python -m backend.worker.role_request_email_worker`.

### Preusmeravanje test adresa

Demo nalozi imaju izmišljene adrese. Kada je `EMAIL_REDIRECT_TO` zadat, poruke za domen `EMAIL_REDIRECT_DOMAIN` (podrazumevano `fishing.local`) isporučuju se u to jedno sanduče. Sve ostale adrese se ne menjaju. Preko SMTP-a zaglavlje `To` zadržava prvobitnu adresu, a preko Brevo-a se ona dodaje u naslov kao `[za: ...]`. Prazna vrednost isključuje preusmeravanje.

Preusmeravanje zavisi samo od domena. Nalog registrovan sa izmišljenom adresom na drugom domenu neće biti preusmeren. Aplikacija ne proverava da li adresa postoji (nema verifikacije imejla).
