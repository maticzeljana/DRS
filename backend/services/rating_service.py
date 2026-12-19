"""Ocene i omiljene lokacije. Ne zna ništa o HTTP-u."""
from sqlalchemy.exc import IntegrityError

from backend.bootstrap.extensions import db
from backend.domain import NotFoundError, PermissionDeniedError
from backend.infra.persistence.models import Location
from backend.infra.persistence.models.favorite import Favorite
from backend.infra.persistence.models.rating import Rating


def _get_location(location_id: int) -> Location:
    location = db.session.get(Location, location_id)
    if location is None:
        raise NotFoundError("Lokacija ne postoji.")
    return location


def set_rating(location_id: int, user_id: int, value: int) -> None:
    """Upisuje ocenu ili menja već datu. Autor ne ocenjuje svoju lokaciju."""
    location = _get_location(location_id)
    if location.author_id == user_id:
        raise PermissionDeniedError("Autor ne može da oceni svoju lokaciju.")

    rating = db.session.get(Rating, (user_id, location_id))
    if rating is not None:
        rating.value = value
        db.session.commit()
        return

    db.session.add(Rating(user_id=user_id, location_id=location_id, value=value))
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        db.session.get(Rating, (user_id, location_id)).value = value
        db.session.commit()


def remove_rating(location_id: int, user_id: int) -> None:
    _get_location(location_id)
    rating = db.session.get(Rating, (user_id, location_id))
    if rating is not None:
        db.session.delete(rating)
        db.session.commit()


def add_favorite(location_id: int, user_id: int) -> None:
    """Dodaje u omiljene. Ako je već tamo, ništa se ne menja."""
    _get_location(location_id)
    if db.session.get(Favorite, (user_id, location_id)) is not None:
        return
    db.session.add(Favorite(user_id=user_id, location_id=location_id))
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()  # već dodato istovremenim zahtevom


def remove_favorite(location_id: int, user_id: int) -> None:
    _get_location(location_id)
    favorite = db.session.get(Favorite, (user_id, location_id))
    if favorite is not None:
        db.session.delete(favorite)
        db.session.commit()