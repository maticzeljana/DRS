#!/bin/sh
# STUB(Nikolina): minimalno pokretanje, da Engine slika može da se proba.
set -e
flask --app backend.run db upgrade
exec gunicorn --workers 1 --threads 100 --bind "0.0.0.0:${PORT:-5000}" "backend.bootstrap:create_app()"
