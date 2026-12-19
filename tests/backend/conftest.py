import os

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/test")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-test-secret-test-secret-12")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")

import fakeredis  # noqa: E402
import pytest  # noqa: E402

from backend.bootstrap import create_app  # noqa: E402
from backend.infra.redis import reset_redis, set_redis  # noqa: E402


@pytest.fixture(scope="session")
def app():
    app = create_app()
    app.config.update(TESTING=True)
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture(autouse=True)
def fake_redis():
    """Svaki test dobija prazan lažni Redis, pa unit testovi nikad ne dotiču pravi."""
    client = fakeredis.FakeRedis(decode_responses=True)
    set_redis(client)
    yield client
    reset_redis()
