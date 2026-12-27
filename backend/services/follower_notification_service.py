import logging

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from backend.bootstrap.extensions import db
from backend.infra.persistence.models import Follow, Location
from backend.infra.persistence.models.catch import Catch
from backend.infra.websocket.service import emit_to_user


logger = logging.getLogger(__name__)

NEW_CATCH_EVENT = "new_catch"


def notify_followers(catch_id: int) -> None:
    """Obaveštava pratioce lokacije o novom ulovu."""

    statement = (
        select(
            Follow.user_id,
            Catch.location_id,
            Location.name.label("location_name"),
            Catch.species,
            Catch.weight_kg,
            Catch.length_cm,
        )
        .select_from(Catch)
        .join(Location, Location.id == Catch.location_id)
        .join(Follow, Follow.location_id == Catch.location_id)
        .where(
            Catch.id == catch_id,
            Follow.user_id != Catch.user_id,
        )
    )

    try:
        with db.engine.connect() as connection:
            followers = connection.execute(statement).all()

    except SQLAlchemyError:
        logger.exception(
            "Failed to retrieve followers for catch %s.",
            catch_id,
        )
        return

    for follower in followers:
        payload = {
            "catch_id": catch_id,
            "location_id": follower.location_id,
            "location_name": follower.location_name,
            "species": follower.species,
            "weight_kg": follower.weight_kg,
            "length_cm": follower.length_cm,
            "message": (
                f"Novi ulov na lokaciji "
                f"{follower.location_name}: "
                f"{follower.species} ({follower.weight_kg} kg)."
            ),
        }

        try:
            emit_to_user(
                follower.user_id,
                NEW_CATCH_EVENT,
                payload,
            )
        except Exception:
            logger.exception(
                "Failed to notify user %s about catch %s.",
                follower.user_id,
                catch_id,
            )