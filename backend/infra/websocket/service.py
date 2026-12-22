from backend.bootstrap.extensions import socketio
import logging

logger = logging.getLogger(__name__)
ADMINS_ROOM = "admins"


def user_room(user_id: int) -> str:
    return f"user:{user_id}"


def emit_to_room(room: str, event: str, data: dict) -> None:
    """Poziva se iz backend servisa, npr. posle uspešnog db.session.commit()."""
    socketio.emit(event, data, to=room, namespace="/")


def emit_to_admins(event: str, data: dict) -> None:
    emit_to_room(ADMINS_ROOM, event, data)


def emit_to_user(user_id: int, event: str, data: dict) -> None:
    emit_to_room(user_room(user_id), event, data)

def disconnect_user(user_id: int) -> None:
    """Disconnect all local Socket.IO sessions for one deleted account."""
    try:
        server = socketio.server

        if server is None:
            return

        sessions = list(
            server.manager.get_participants(
                "/",
                user_room(user_id),
            )
        )

    except Exception:
        logger.exception(
            "Could not list sockets for deleted user %s",
            user_id,
        )
        return

    for sid, _ in sessions:
        try:
            server.disconnect(sid, namespace="/")

        except Exception:
            logger.exception(
                "Could not disconnect a socket for deleted user %s",
                user_id,
            )