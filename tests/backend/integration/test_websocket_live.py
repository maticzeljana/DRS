import os

import jwt
import pytest
import requests
import socketio
from redis import Redis


BASE_URL = os.getenv(
    "DRS_INTEGRATION_BASE_URL",
    "http://127.0.0.1:5000",
)

REDIS_URL = os.getenv(
    "DRS_INTEGRATION_REDIS_URL",
    "redis://localhost:6379/0",
)

ORIGIN = os.getenv(
    "DRS_INTEGRATION_ORIGIN",
    "http://localhost:4200",
)

pytestmark = pytest.mark.skipif(
    os.getenv("DRS_INTEGRATION_TESTS") != "1",
    reason="Zahteva pokrenutu aplikaciju i pravi Redis.",
)


@pytest.fixture(scope="module", autouse=True)
def check_backend():
    response = requests.get(
        f"{BASE_URL}/api/health",
        timeout=5,
    )
    response.raise_for_status()


@pytest.fixture
def real_redis():
    client = Redis.from_url(
        REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )

    client.ping()

    yield client

    client.close()


def login():
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={
            "email": "angler@fishing.local",
            "password": os.getenv(
                "DRS_INTEGRATION_PASSWORD",
                "Test1234!",
            ),
        },
        timeout=10,
    )

    response.raise_for_status()

    return response.json()["access_token"]


def create_socket_client():
    return socketio.Client(
        reconnection=False,
        request_timeout=5,
        websocket_extra_options={
            "origin": ORIGIN,
        },
    )


def connect_with_token(token):
    client = create_socket_client()

    try:
        client.connect(
            BASE_URL,
            auth={"token": token},
            transports=["websocket"],
            wait_timeout=5,
        )

        assert client.connected

    finally:
        if client.connected:
            client.disconnect()


def assert_connection_rejected(auth):
    client = create_socket_client()
    errors = []

    @client.on("connect_error")
    def on_connect_error(data):
        errors.append(data)

    try:
        with pytest.raises(socketio.exceptions.ConnectionError):
            client.connect(
                BASE_URL,
                auth=auth,
                transports=["websocket"],
                wait_timeout=5,
            )

        assert not client.connected

        assert any(
            "rejected" in str(error).lower()
            for error in errors
        ), errors

    finally:
        if client.connected:
            client.disconnect()


def test_real_websocket_accepts_valid_jwt():
    token = login()

    connect_with_token(token)


@pytest.mark.parametrize(
    "auth",
    [
        {},
        {"token": "invalid-token"},
    ],
    ids=[
        "missing-token",
        "invalid-token",
    ],
)
def test_real_websocket_rejects_invalid_jwt(auth):
    assert_connection_rejected(auth)


def test_real_websocket_rejects_revoked_jwt(real_redis):
    token = login()
    other_token = login()

    # Token mora raditi pre odjave.
    connect_with_token(token)

    # Čitamo JTI radi provere Redis ključa.
    # Autentifikaciju i validaciju potpisa vrši server.
    claims = jwt.decode(
        token,
        options={"verify_signature": False},
    )

    key = f"jwt_blacklist:{claims['jti']}"

    assert not real_redis.exists(key)

    response = requests.post(
        f"{BASE_URL}/api/auth/logout",
        headers={
            "Authorization": f"Bearer {token}",
        },
        timeout=10,
    )

    assert response.status_code == 200

    # Provera stvarnog Redis adaptera nakon odjave.
    assert real_redis.exists(key)
    assert real_redis.ttl(key) > 0

    # Opozvani token više ne sme da uspostavi konekciju.
    assert_connection_rejected({"token": token})

    # Drugi token istog korisnika mora i dalje da radi.
    connect_with_token(other_token)