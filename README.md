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
| Antonija | Mitić | Weather forecast and catch log, comments |
| Nikolina | Todorović | Following, email, real-time events, reports |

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

### Running the full application with Docker Compose

Docker Desktop is required. Configure the root `.env` file as described above.

From the project root, build and start all services:

```bash
docker compose up --build -d
```

The following services are started automatically:

| Service | Description | Address |
|---------|-------------|---------|
| client | Angular application served by nginx | http://localhost |
| engine | Flask API and Socket.IO served by Gunicorn | http://localhost:5000 |
| worker | Background email notification worker | Internal |
| db | PostgreSQL 16 | localhost:5432 |
| redis | Redis 7 | localhost:6379 |

The Engine automatically applies database migrations before starting
Gunicorn with one worker and multiple threads.

The email worker uses the same Docker image as the Engine and runs
as a separate container. Configure either SMTP or the Brevo HTTP API
for email delivery.

Check service status:

```bash
docker compose ps
```

View application logs:

```bash
docker compose logs -f engine
docker compose logs -f worker
docker compose logs -f client
```

Verify backend availability:

```text
http://localhost:5000/api/health
```

To populate a new database with development seed data:

```bash
docker compose exec engine python -m flask --app backend.bootstrap:create_app seed
```

Stop all services:

```bash
docker compose down
```

Database data is preserved in a named Docker volume.
Running `docker compose down -v` also removes the database volume.

#### Frontend runtime configuration

The frontend supports the following optional environment variables:

| Variable | Default value |
|----------|---------------|
| API_URL | http://localhost:5000/api |
| SOCKET_URL | http://localhost:5000 |

These values can be configured without rebuilding the frontend image.
When accessing the application from another computer, configure the
backend addresses and allowed origins accordingly.

### Running locally without application containers

The following steps describe how to run the backend, frontend and
email worker manually while using Docker for PostgreSQL and Redis.


### 2. Database and Redis

```
docker compose up -d db redis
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
```

Windows (PowerShell):

```
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
```

### 4. Database migrations

With the virtual environment active, from the project root:

```
flask --app backend.run db migrate -m "description"
flask --app backend.run db upgrade
```

Commit the generated file in `db/migrations/versions`.

After migrations, load development seed data:

```bash
flask --app backend.run seed
```

For a richer demonstration dataset used for rankings, profiles, catches and reports:

```bash
flask --app backend.run demo-data
```

With the backend and frontend running, verify the whole system:

```bash
python -m scripts.smoke_system
```

### 5. Cloudinary configuration

Copy `.env.example` to `.env` and set `CLOUDINARY_URL` to the value from the
Cloudinary Dashboard:

```text
CLOUDINARY_URL=cloudinary://API_KEY:API_SECRET@CLOUD_NAME
```

Do not commit the real `.env` or Cloudinary credentials.

Start the backend after migrations:

Linux and macOS:

```bash
python -m backend.run
```

Windows (PowerShell):

```powershell
python -m backend.run
```

The API is available at http://localhost:5000/api/health.

### 6. Frontend

```
cd frontend
npm install
npm start
```

The application is available at http://localhost:4200.

### 7. Role request email worker

Role request approval and rejection notifications use a
transactional outbox stored in PostgreSQL.

When using the default SMTP provider, configure the following settings
in `.env` before starting the worker:

- `SMTP_HOST`
- `SMTP_PORT`
- `SMTP_USERNAME`
- `SMTP_PASSWORD`
- `SMTP_FROM`
- `SMTP_USE_TLS`
- `SMTP_USE_SSL`

With the virtual environment active, open a separate terminal
from the project root and run:

```bash
python -m backend.worker.role_request_email_worker
```

The worker must remain running to deliver role request notifications.

- Admin decisions and notification records are saved in the same database transaction.
- Notifications remain stored when the worker is offline.
- Temporary delivery failures are retried automatically with exponential backoff.
- After five unsuccessful attempts, the notification is marked as failed.
- Email delivery failures do not undo completed admin decisions.

Notification status and delivery attempts are stored in the
`role_request_emails` table.

The outbox provides persistent delivery attempts, but duplicate
emails are possible if the worker crashes after SMTP accepts
a message and before the database transaction commits.

### Gmail SMTP configuration

1. Enable 2-Step Verification on your Google account.
2. Generate an App Password at https://myaccount.google.com/apppasswords.
3. Set SMTP_USERNAME and SMTP_FROM to your Gmail address.
4. Set SMTP_PASSWORD to the generated 16-character App Password.
5. Restart the backend and email worker.

### Email delivery providers

The application supports two email delivery providers:

| Provider | Configuration | Recommended environment |
|----------|---------------|-------------------------|
| SMTP | EMAIL_PROVIDER=smtp | Local development |
| Brevo HTTP API | EMAIL_PROVIDER=brevo | Render deployment |

SMTP is the default provider when EMAIL_PROVIDER is not specified.

Both providers use the existing email notification processing
infrastructure, including persistent delivery attempts and retry handling
for role request notifications.

#### Brevo HTTP API configuration

Create a Brevo account, verify the sender email address and generate
an API key with transactional email permissions.

Configure the following environment variables:

```dotenv
EMAIL_PROVIDER=brevo
BREVO_API_KEY=your_brevo_api_key
BREVO_SENDER_EMAIL=your_verified_sender@example.com
BREVO_SENDER_NAME=DRS Fishing
```

Never commit real API keys or credentials to the repository.

#### Email worker configuration

The RUN_EMAIL_WORKER environment variable controls whether the email
worker starts alongside Gunicorn inside the same service.

| Value | Behaviour |
|-------|-----------|
| false | Run the email worker separately |
| true | Start the email worker alongside Gunicorn |

Docker Compose uses a separate worker container and explicitly disables
the embedded worker in the Engine container.

#### Render deployment

Configure the following environment variables on Render:

```dotenv
EMAIL_PROVIDER=brevo
BREVO_API_KEY=your_brevo_api_key
BREVO_SENDER_EMAIL=your_verified_sender@example.com
BREVO_SENDER_NAME=DRS Fishing
RUN_EMAIL_WORKER=true
```

Use the existing backend/start.sh startup script.

The startup script applies database migrations before launching
Gunicorn and the email worker.

The process supervisor starts the email worker using Python
multiprocessing, monitors both processes and handles graceful shutdown.
If either process exits unexpectedly, the supervisor exits with a
non-zero status to allow the hosting platform to restart the service.


### 8. Stopping

```
docker compose down
```

Add `-v` to also delete the database data.

## Testing

Install backend development dependencies:

```bash
pip install -r backend/requirements-dev.txt
```

### Backend unit and role request integration tests

```bash
python -m pytest tests/backend/unit -v
python -m pytest tests/backend/integration/test_role_requests.py -v
```

### PostgreSQL integration tests

Set `DRS_TEST_POSTGRES_URL` to the connection URL of a migrated
PostgreSQL test database before running:

```bash
python -m pytest tests/backend/integration/test_admin_concurrency_postgres.py -v
```

These tests verify concurrent admin decisions, database uniqueness
constraints and notification persistence.

The email worker must be stopped during these tests.

### Frontend tests

From the frontend directory:

```bash
npm ci
npm test -- --watch=false --browsers=ChromeHeadless
npm run build
```

### Continuous integration

GitHub Actions automatically runs backend unit tests, role request
integration tests, PostgreSQL concurrency tests, database migration
checks, frontend tests and the frontend production build.

## Team Workflow

- Work on branches named `feature/name-of-feature` and merge into `main` through pull requests.
- CI builds the backend and the frontend on every push.
- Commit `package-lock.json` together with `package.json` when adding frontend packages.
- Add every new environment variable to `.env.example` with a short comment, and never put secrets there.
- Never commit `.env`.