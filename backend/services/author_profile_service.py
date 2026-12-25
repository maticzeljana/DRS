from sqlalchemy import select

from backend.bootstrap.extensions import db
from backend.domain import NotFoundError, UserRole
from backend.infra.persistence.models import Location, User
from backend.infra.persistence.models.catch import Catch
from backend.services import location_service
from backend.services.author_ranking_service import get_author_rating
from backend.services.ids import is_db_id


def _biggest_catch(author_id: int) -> dict | None:
    row = db.session.execute(
        select(Catch, Location.name, User.first_name, User.last_name)
        .join(Location, Location.id == Catch.location_id)
        .join(User, User.id == Catch.user_id)
        .where(Location.author_id == author_id)
        .order_by(Catch.weight_kg.desc(), Catch.caught_on, Catch.id)
        .limit(1)
    ).first()
    if row is None:
        return None
    catch, location_name, first_name, last_name = row
    return {
        "species": catch.species,
        "weight_kg": catch.weight_kg,
        "length_cm": catch.length_cm,
        "caught_on": catch.caught_on,
        "image_url": catch.image_url,
        "location_id": catch.location_id,
        "location_name": location_name,
        "angler_name": f"{first_name} {last_name}",
    }


def get_profile(author_id: int, viewer_id: int) -> dict:
    author = db.session.get(User, author_id) if is_db_id(author_id) else None
    if author is None or not author.has_role(UserRole.AUTHOR):
        raise NotFoundError("Autor nije pronađen.")

    locations = db.session.scalars(
        select(Location).where(Location.author_id == author_id).order_by(Location.id.desc())
    ).unique().all()
    location_service.attach_stats(locations, viewer_id)
    rating = get_author_rating(author_id)

    return {
        "id": author.id,
        "first_name": author.first_name,
        "last_name": author.last_name,
        "country": author.country,
        "image_url": author.image_url,
        "joined_at": author.created_at,
        "locations_count": len(locations),
        "average_rating": None if rating is None else round(rating, 2),
        "biggest_catch": _biggest_catch(author_id),
        "locations": locations,
    }
