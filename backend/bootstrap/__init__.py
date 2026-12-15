from flask import Flask

from backend.api import api

from .config import Config
from .extensions import cors, db, jwt, migrate, socketio


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    origins = app.config["ALLOWED_ORIGINS"]
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(app, origins=origins)
    socketio.init_app(app, cors_allowed_origins=origins, async_mode="threading")

    # Uvoz modela da bi Alembic video sve tabele
    import backend.infra.persistence.models
    from backend.infra.persistence.seeds import register_seed_command

    register_seed_command(app)

    # Nove blueprint-ove registrovati ovde.
    app.register_blueprint(api)

    return app
