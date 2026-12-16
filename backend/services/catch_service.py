"""Poslovna logika dnevnika ulova. Ne zna ništa o HTTP-u."""
from sqlalchemy.exc import IntegrityError

from backend.bootstrap.extensions import db
from backend.infra.persistence.models.catch import Catch


class CatchNotFound(Exception):
    pass


class NotCatchOwner(Exception):
    pass


class LocationNotFound(Exception):
    pass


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


def create(user_id: int, location_id: int, data: dict) -> Catch:
    catch = Catch(user_id=user_id, location_id=location_id, **data)
    db.session.add(catch)
    try:
        db.session.commit()
    except IntegrityError:
        # FK ka locations.id nije zadovoljen -> lokacija ne postoji
        db.session.rollback()
        raise LocationNotFound() from None
    return catch


def get_own(catch_id: int, user_id: int) -> Catch:
    catch = db.session.get(Catch, catch_id)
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
