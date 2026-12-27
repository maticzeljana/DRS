#!/bin/sh

set -eu

PORT="${PORT:-5000}"

export FLASK_DEBUG=false

echo "Running database migrations..."

python -m flask --app backend.bootstrap:create_app db upgrade

echo "Database migrations completed successfully."

echo "Starting Engine on port ${PORT}..."

exec gunicorn \
    --workers 1 \
    --worker-class gthread \
    --threads 100 \
    --bind "0.0.0.0:${PORT}" \
    --access-logfile - \
    --error-logfile - \
    --log-level info \
    "backend.bootstrap:create_app()"