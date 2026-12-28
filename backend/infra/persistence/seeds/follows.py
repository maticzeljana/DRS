import logging

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from backend.bootstrap.extensions import db
from backend.infra.persistence.models import Follow, Location, User


logger = logging.getLogger(__name__)

ORDER = 50


SEED_FOLLOWS = [
    ("angler@fishing.local", "Dunav kod Banatske Palanke"),
    ("angler@fishing.local", "Srebrno jezero"),
    ("admin@fishing.local", "Dunav kod Banatske Palanke"),
    ("author@fishing.local", "Palićko jezero"),
]


def seed() -> None:
    """Dodaje demonstracione podatke za praćenje lokacija."""

    author_id = db.session.scalar(
        select(User.id).where(
            User.email == "author@fishing.local"
        )
    )

    if author_id is None:
        logger.warning(
            "Follow seed skipped: demo author does not exist."
        )
        return

    for email, location_name in SEED_FOLLOWS:
        user_id = db.session.scalar(
            select(User.id).where(User.email == email)
        )

        if user_id is None:
            logger.warning(
                "Follow seed skipped: demo user %s does not exist.",
                email,
            )
            continue

        location_id = db.session.scalar(
            select(Location.id).where(
                Location.name == location_name,
                Location.author_id == author_id,
            )
        )

        if location_id is None:
            logger.warning(
                "Follow seed skipped: location %s does not exist.",
                location_name,
            )
            continue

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

        db.session.execute(statement)