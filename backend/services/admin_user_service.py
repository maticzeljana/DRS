from sqlalchemy import delete, select

from backend.bootstrap.extensions import db
from backend.domain import ConflictError, NotFoundError
from backend.infra.persistence.models import User
from backend.infra.websocket.service import disconnect_user
from backend.services.author_ranking_service import invalidate_rankings


def list_users():
    statement = select(
        User.id, User.first_name, User.last_name, User.email, User.role
    ).order_by(User.last_name, User.first_name, User.id)
    return db.session.execute(statement).mappings().all()


def delete_user(admin_id: int, user_id: int) -> None:
    if admin_id == user_id:
        raise ConflictError("Ne možete obrisati sopstveni nalog.")

    if user_id > 2_147_483_647:
        raise NotFoundError("Korisnik nije pronađen.")

    try:
        result = db.session.execute(delete(User).where(User.id == user_id))
        if result.rowcount == 0:
            raise NotFoundError("Korisnik nije pronađen.")
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    # Sa korisnikom se brišu i njegove lokacije, ocene i omiljene.
    invalidate_rankings()
    disconnect_user(user_id)