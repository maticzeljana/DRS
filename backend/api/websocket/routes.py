"""Socket.IO handleri; klijent se povezuje sa auth={"token": "<JWT>"}."""

from flask import current_app
from flask_jwt_extended import decode_token
from flask_jwt_extended.exceptions import JWTExtendedException
from flask_socketio import join_room
from jwt.exceptions import PyJWTError
from redis.exceptions import RedisError

from backend.bootstrap.extensions import socketio
from backend.domain import UserRole
from backend.infra.persistence.models import User
from backend.infra.websocket.service import ADMINS_ROOM, token_room, user_room


def handle_connect(auth=None):
    """Odbija neautentifikovane konekcije i određuje sobe na serveru."""
    token = auth.get("token") if isinstance(auth, dict) else None
    if not isinstance(token, str) or not token:
        return False

    try:
        claims = decode_token(token)
        # decode_token proverava potpis i istek, ali ne tip ni crnu listu.
        if claims.get("type") != "access" or not claims.get("exp"):
            return False
        identity = claims.get(current_app.config["JWT_IDENTITY_CLAIM"])
        jti = claims.get("jti")
        if not isinstance(identity, str) or not isinstance(jti, str) or not jti:
            return False
        user_id = int(identity)
    except (PyJWTError, JWTExtendedException, TypeError, ValueError):
        return False

    from backend.api import websocket as websocket_api

    # Registrujemo konekciju u sobi tokena pre provere opoziva
    # kako odjava tokom povezivanja ne bi propustila ovu konekciju.
    join_room(token_room(jti))

    try:
        if websocket_api.is_token_blacklisted(jti):
            return False
    except RedisError:
        # Ne prihvatamo token ako ne možemo da proverimo da li je odjavljen.
        current_app.logger.warning("WebSocket: Redis provera tokena nije dostupna.")
        return False

    user = websocket_api.db.session.get(User, user_id)
    if user is None:
        return False

    join_room(user_room(user.id))
    # Uloga se čita iz baze, nikada iz auth podataka ili JWT claim-a role.
    if user.has_role(UserRole.ADMIN):
        join_room(ADMINS_ROOM)

    # Flask-SocketIO automatski uklanja SID iz svih soba pri disconnect-u.


def register_socket_handlers() -> None:
    socketio.on_event("connect", handle_connect, namespace="/")
