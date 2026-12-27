#!/bin/sh

set -eu

PORT="${PORT:-5000}"
RUN_EMAIL_WORKER="${RUN_EMAIL_WORKER:-false}"

export FLASK_DEBUG=false

case "$RUN_EMAIL_WORKER" in
    true|false)
        ;;
    *)
        echo "RUN_EMAIL_WORKER must be true or false." >&2
        exit 1
        ;;
esac

echo "Running database migrations..."

python -m flask --app backend.bootstrap:create_app db upgrade

echo "Database migrations completed successfully."

echo "Starting Engine on port ${PORT}..."

set -- gunicorn \
    --workers 1 \
    --worker-class gthread \
    --threads 100 \
    --bind "0.0.0.0:${PORT}" \
    --access-logfile - \
    --error-logfile - \
    --log-level info \
    "backend.bootstrap:create_app()"

if [ "$RUN_EMAIL_WORKER" = "true" ]; then
    echo "Starting Engine with email worker..."
    exec python -m backend.run_with_worker "$@"
fi

echo "Starting Engine without an embedded email worker..."
exec "$@"