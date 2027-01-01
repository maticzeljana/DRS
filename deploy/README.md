# Tri računara

| Računar | Compose fajl | Primer env fajla |
|---|---|---|
| A: Client | `compose.frontend.yaml` | `frontend.env.example` |
| B: Engine i worker | `compose.backend.yaml` | `backend.env.example` |
| C: PostgreSQL i Redis | `compose.db.yaml` | `db.env.example` |

Redosled pokretanja je C, B, A. Kompletno uputstvo: [docs/deployment.md](../docs/deployment.md).
