from flask import Flask

from .config import Config
from .extensions import cors, db, jwt, migrate, socketio


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    origins = app.config["ALLOWED_ORIGINS"]
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    from backend.infra.security.auth import register_jwt_handlers

    register_jwt_handlers(jwt)
    cors.init_app(app, origins=origins)
    socketio.init_app(app, cors_allowed_origins=origins, async_mode="threading")

    # Uvoz modela da bi Alembic video sve tabele (paket ih uvozi automatski).
    import backend.infra.persistence.models  # noqa: F401
    from backend.infra.persistence.seeds import register_seed_command

    register_seed_command(app)

    # Uvozi se ovde (ne na vrhu fajla) da izbegne kružni uvoz sa modelima.
    from backend.api import api

    # Nove blueprint-ove registrovati ovde.
    app.register_blueprint(api)

    from backend.api.websocket.routes import register_socket_handlers

    register_socket_handlers()

    return app
