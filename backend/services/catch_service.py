"""Poslovna logika dnevnika ulova. Ne zna ništa o HTTP-u."""
from sqlalchemy import text

from backend.bootstrap.extensions import db
from backend.infra.persistence.models.catch import Catch
from backend.services.ids import is_db_id

from backend.services.follower_notification_service import notify_followers

class CatchNotFound(Exception):
    pass


class NotCatchOwner(Exception):
    pass


class LocationNotFound(Exception):
    pass


def _location_exists(location_id: int) -> bool:
    # Proverava tabelu locations direktno, bez uvoza Jovaninog modela (dogovor tima).
    # Prevelik id ne šaljemo u bazu (izazvao bi grešku 500), sigurno ne postoji.
    if not is_db_id(location_id):
        return False
    return db.session.execute(
        text("SELECT 1 FROM locations WHERE id = :id"), {"id": location_id}
    ).first() is not None


def ensure_location_exists(location_id: int) -> None:
    """Baca LocationNotFound ako lokacija ne postoji. Ruta je zove PRE slanja slike,
    da neuspeo zahtev ne ostavi sliku u skladištu bez zapisa u bazi."""
    if not _location_exists(location_id):
        raise LocationNotFound()


def list_for_location(location_id: int) -> list[Catch]:
    return (
        Catch.query.filter_by(location_id=location_id)
        .order_by(Catch.caught_on.desc(), Catch.id.desc())
        .all()
    )


def record_for_location(location_id: int) -> Catch | None:
    """Rekordni ulov = najteža riba na lokaciji."""
    return (
        Catch.query.filter_by(location_id=location_id)
        .order_by(Catch.weight_kg.desc(), Catch.caught_on.asc())
        .first()
    )


def list_for_user(user_id: int) -> list[Catch]:
    return (
        Catch.query.filter_by(user_id=user_id)
        .order_by(Catch.caught_on.desc(), Catch.id.desc())
        .all()
    )


def create(
    user_id: int,
    location_id: int,
    data: dict,
    image_url: str | None = None,
) -> Catch:
    # Lokaciju proveravamo eksplicitno pre upisa.
    if not _location_exists(location_id):
        raise LocationNotFound()

    catch = Catch(
        user_id=user_id,
        location_id=location_id,
        image_url=image_url,
        **data,
    )

    db.session.add(catch)
    db.session.flush()

    catch_id = catch.id

    db.session.commit()

    # Obaveštenja šaljemo tek nakon uspešnog čuvanja ulova.
    notify_followers(catch_id)

    return catch


def get_own(catch_id: int, user_id: int) -> Catch:
    catch = db.session.get(Catch, catch_id) if is_db_id(catch_id) else None
    if catch is None:
        raise CatchNotFound()
    if catch.user_id != user_id:
        raise NotCatchOwner()
    return catch


def update(catch_id: int, user_id: int, data: dict) -> Catch:
    catch = get_own(catch_id, user_id)
    for key, value in data.items():
        setattr(catch, key, value)
    db.session.commit()
    return catch


def delete(catch_id: int, user_id: int) -> None:
    catch = get_own(catch_id, user_id)
    db.session.delete(catch)
    db.session.commit()
