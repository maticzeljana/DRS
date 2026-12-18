from backend.bootstrap.extensions import socketio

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
