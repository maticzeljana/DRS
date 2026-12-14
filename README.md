# Platforma za ribolovne lokacije

## Baza i Redis
    cp .env.example .env
    docker compose up -d

## Backend (iz korena projekta)
    python -m venv venv
    source venv/bin/activate        # Windows: venv\Scripts\activate
    pip install -r backend/requirements.txt
    python -m backend.run           # http://localhost:5000/api/health

Migracije: `flask --app backend.run db migrate -m "opis"`, pa `flask --app backend.run db upgrade` (uvek iz korena).

## Frontend
    cd frontend
    npm install
    npm start                       # http://localhost:4200

Grane: feature/ime-celina
