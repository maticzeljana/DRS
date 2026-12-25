
from flask import current_app
from sqlalchemy import func, select

from backend.bootstrap.extensions import db
from backend.infra.persistence.models import Location, User
from backend.infra.persistence.models.rating import Rating
from backend.infra.redis.cache import get_or_load, invalidate

CACHE_NAMESPACE = "top_authors"
POPULAR_LOCATIONS_NAMESPACE = "popular_locations"


def invalidate_rankings() -> None:
    """Poništava top autore i popularne lokacije posle promene podataka."""
    invalidate(CACHE_NAMESPACE, POPULAR_LOCATIONS_NAMESPACE)


def _location_averages():
    """Podupit: prosečna ocena svake ocenjene lokacije i njen autor."""
    return (
        select(Location.author_id, func.avg(Rating.value).label("average"))
        .join(Rating, Rating.location_id == Location.id)
        .group_by(Location.id, Location.author_id)
        .subquery()
    )


def get_top_authors(limit: int) -> list[dict]:
    """Najbolje ocenjeni autori, od najboljeg. Izjednačene razdvaja broj ocenjenih lokacija."""
    averages = _location_averages()
    score = func.avg(averages.c.average)
    rated = func.count()
    statement = (
        select(
            User.id.label("author_id"),
            User.first_name,
            User.last_name,
            score.label("average_rating"),
            rated.label("rated_locations"),
        )
        .join(averages, averages.c.author_id == User.id)
        .group_by(User.id, User.first_name, User.last_name)
        .order_by(score.desc(), rated.desc(), User.id)
        .limit(limit)
    )
    return [
        {**row, "average_rating": float(row["average_rating"])}
        for row in db.session.execute(statement).mappings()
    ]


def get_author_rating(author_id: int) -> float | None:
    """Ocena jednog autora, ili None ako nema nijednu ocenjenu lokaciju."""
    averages = _location_averages()
    value = db.session.scalar(
        select(func.avg(averages.c.average)).where(averages.c.author_id == author_id)
    )
    return None if value is None else float(value)


def get_top_authors_cached(limit: int) -> list[dict]:
    """Ista lista, iz keša. Za prikaz na sajtu; izveštaj čita direktno iz baze."""
    return get_or_load(
        CACHE_NAMESPACE,
        f"limit={limit}",
        current_app.config["CACHE_TTL_SECONDS"],
        lambda: get_top_authors(limit),
    )
