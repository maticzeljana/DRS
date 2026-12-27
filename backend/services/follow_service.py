from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError

from backend.bootstrap.extensions import db
from backend.infra.persistence.models import Follow
from backend.services import location_service


def follow_location(location_id: int, user_id: int) -> None:
    """Omogućava korisniku da prati lokaciju."""

    location_service.get(location_id)

    statement = (
        insert(Follow)
        .values(
            user_id=user_id,
            location_id=location_id,
        )
        .on_conflict_do_nothing(
            index_elements=["user_id", "location_id"]
        )
    )

    try:
        db.session.execute(statement)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise


def unfollow_location(location_id: int, user_id: int) -> None:
    """Prekida praćenje lokacije."""

    location_service.get(location_id)

    statement = delete(Follow).where(
        Follow.user_id == user_id,
        Follow.location_id == location_id,
    )

    try:
        db.session.execute(statement)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise


def is_following(location_id: int, user_id: int) -> bool:
    """Proverava da li korisnik prati lokaciju."""

    location_service.get(location_id)

    return db.session.get(
        Follow,
        (user_id, location_id),
    ) is not None