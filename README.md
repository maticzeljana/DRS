# Fishing Locations and Catch Sharing Platform

A distributed web application for anglers to discover and share fishing locations, record their catches, and check fishing conditions based on weather data.

## Project Information

| Item | Details |
|---|---|
| Course | Distributed Computer Systems (DRS) |
| Academic Year | 2026/2027 |
| Team | 5 |
| Project Topic | Fishing Locations and Catch Sharing Platform |
| Status | In Development |

## Team Members

| First Name | Last Name | Area of Responsibility |
|---|---|---|
| Željana | Matić | Authentication, users and roles |
| Jovana | Živanović | Locations, ratings, favorites, author profile |
| Antonija | Mitić | Weather forecast and catch log |
| Nikolina | Todorović | Comments, following, email, real-time events, reports |

## Project Overview

The system consists of four components: a web client, an application engine, a relational database and a Redis instance. The client communicates with the engine over REST and WebSocket. Only the engine accesses the database, Redis and the external weather API. Slow tasks (fishing score calculation, email sending and PDF reports) run in separate Python processes, so they do not block HTTP requests.

## Main Features

- User registration, JWT authentication and role-based authorization (angler, author, admin).
- Login attempt tracking with temporary lockout and token blacklist on logout.
- Fishing location publishing and management, with ratings, comments, favorites and following.
- Personal catch log and record catch per location.
- Weather forecast and fishing suitability score, with timeout and circuit breaker for the external API.
- Real-time notifications (WebSocket) and email notifications.
- Cached popular locations and top authors, with defined TTL and cache invalidation.
- Admin user management, statistics and PDF reports.

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | Angular, TypeScript |
| Backend | Python 3.12, Flask, SQLAlchemy, Flask-Migrate |
| Database | PostgreSQL |
| Caching | Redis |
| Background Processing | Python multiprocessing |
| Real-Time Communication | WebSocket (Flask-SocketIO) |
| External Services | Open-Meteo, SMTP |
| Infrastructure | Docker, Docker Compose |
| Continuous Integration | GitHub Actions |

## Architecture

The backend is layered, so that business rules do not depend on frameworks or infrastructure:

| Folder | Responsibility |
|---|---|
| `backend/api` | REST routes, request validation, WebSocket handlers |
| `backend/services` | Use cases and application logic |
| `backend/domain` | Business rules and entities, without Flask or database code |
| `backend/infra` | Database, Redis, email, image storage, reports, security and weather client |
| `backend/worker` | Separate processes for background jobs |
| `backend/bootstrap` | Application factory, configuration and extensions |

Dependencies point inwards: `api` calls `services`, `services` use `domain`, and `infra` implements the external parts.

## Project Structure

```
.
├── backend/        Flask application
├── frontend/       Angular application
├── db/migrations/  Database migrations
├── tests/          Backend unit and integration tests
├── scripts/        Helper scripts
├── docs/           Documentation
├── compose.yaml    Docker Compose entry point
└── .github/        CI workflow
```

## Getting Started

### Prerequisites

- Docker Desktop
- Python 3.12
- Node.js 22 (LTS)
- Git

### 1. Configuration

Linux and macOS:

```
cp .env.example .env
```

Windows (PowerShell):

```
Copy-Item .env.example .env
```

The `.env` file is not committed. Adjust values only if needed.

### 2. Database and Redis

```
docker compose up -d
docker compose ps
```

The `db` service should become `healthy`.

### 3. Backend

Run everything from the project root.

Linux and macOS:

```
python -m venv venv
source venv/bin/activate
pip install -r backend/requirements.txt
python -m backend.run
```

Windows (PowerShell):

```
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
python -m backend.run
```

The API is available at http://localhost:5000/api/health.

### 4. Database migrations

With the virtual environment active, from the project root:

```
flask --app backend.run db migrate -m "description"
flask --app backend.run db upgrade
```

Commit the generated file in `db/migrations/versions`.

### 5. Frontend

```
cd frontend
npm install
npm start
```

The application is available at http://localhost:4200.

### 6. Stopping

```
docker compose down
```

Add `-v` to also delete the database data.

## Team Workflow

- Work on branches named `feature/name-of-feature` and merge into `main` through pull requests.
- CI builds the backend and the frontend on every push.
- Commit `package-lock.json` together with `package.json` when adding frontend packages.
- Add every new environment variable to `.env.example` with a short comment, and never put secrets there.
- Never commit `.env`.