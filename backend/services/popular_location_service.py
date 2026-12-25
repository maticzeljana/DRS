
from flask import current_app
from sqlalchemy import func, or_, select

from backend.bootstrap.extensions import db
from backend.infra.persistence.models import Location, User
from backend.infra.persistence.models.favorite import Favorite
from backend.infra.persistence.models.rating import Rating
from backend.infra.redis.cache import get_or_load

CACHE_NAMESPACE = "popular_locations"


def get_popular_locations(limit: int) -> list[dict]:
    """Lokacije sa bar jednom ocenom ili dodavanjem u omiljene, od najpopularnije."""
    # Ocene i omiljene se broje u odvojenim podupitima, da se redovi ne bi množili.
    ratings = (
        select(
            Rating.location_id,
            func.avg(Rating.value).label("average"),
            func.count().label("total"),
        )
        .group_by(Rating.location_id)
        .subquery()
    )
    favorites = (
        select(Favorite.location_id, func.count().label("total"))
        .group_by(Favorite.location_id)
        .subquery()
    )
    favorites_count = func.coalesce(favorites.c.total, 0)
    statement = (
        select(
            Location.id,
            Location.name,
            Location.water_type,
            Location.image_url,
            Location.author_id,
            User.first_name,
            User.last_name,
            ratings.c.average,
            func.coalesce(ratings.c.total, 0).label("ratings_count"),
            favorites_count.label("favorites_count"),
        )
        .join(User, User.id == Location.author_id)
        .outerjoin(ratings, ratings.c.location_id == Location.id)
        .outerjoin(favorites, favorites.c.location_id == Location.id)
        .where(or_(ratings.c.total.is_not(None), favorites.c.total.is_not(None)))
        .order_by(ratings.c.average.desc().nulls_last(), favorites_count.desc(), Location.id)
        .limit(limit)
    )
    return [
        {
            "id": row.id,
            "name": row.name,
            "water_type": row.water_type,
            "image_url": row.image_url,
            "author_id": row.author_id,
            "author_name": f"{row.first_name} {row.last_name}",
            "average_rating": None if row.average is None else round(float(row.average), 2),
            "ratings_count": row.ratings_count,
            "favorites_count": row.favorites_count,
        }
        for row in db.session.execute(statement)
    ]


def get_popular_locations_cached(limit: int) -> list[dict]:
    return get_or_load(
        CACHE_NAMESPACE,
        f"limit={limit}",
        current_app.config["CACHE_TTL_SECONDS"],
        lambda: get_popular_locations(limit),
    )
