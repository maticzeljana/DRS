from sqlalchemy import func

from backend.bootstrap.extensions import db
from backend.domain import NotFoundError, PermissionDeniedError, UserRole
from backend.infra.media import save_image
from backend.infra.persistence.models import Location, User
from backend.infra.persistence.models.favorite import Favorite
from backend.infra.persistence.models.rating import Rating
from backend.services.author_ranking_service import invalidate_rankings

MAX_DATABASE_ID = 2_147_483_647


def list_all() -> list[Location]:
    return Location.query.order_by(Location.id.desc()).all()


def get(location_id: int) -> Location:
    if location_id > MAX_DATABASE_ID:
        raise NotFoundError("Lokacija nije pronađena.")

    location = db.session.get(Location, location_id)
    if location is None:
        raise NotFoundError("Lokacija ne postoji.")
    return location


def _get_own(location_id: int, user_id: int) -> Location:
    # Prvo se proverava da lokacija postoji, pa da li je korisnik njen autor.
    location = get(location_id)
    if location.author_id != user_id:
        raise PermissionDeniedError("Samo autor lokacije može da je menja ili briše.")
    return location


def create(author_id: int, data: dict) -> Location:
    author = db.session.get(User, author_id)
    if author is None or not author.has_role(UserRole.AUTHOR):
        raise PermissionDeniedError("Samo autori mogu da dodaju lokacije.")
    location = Location(author_id=author_id, **data)
    db.session.add(location)
    db.session.commit()
    invalidate_rankings()
    return location


def update(location_id: int, user_id: int, data: dict) -> Location:
    location = _get_own(location_id, user_id)
    for key, value in data.items():
        setattr(location, key, value)
    db.session.commit()
    invalidate_rankings()
    return location


def delete(location_id: int, user_id: int) -> None:
    location = _get_own(location_id, user_id)
    db.session.delete(location)
    db.session.commit()
    invalidate_rankings()


def set_image(location_id: int, user_id: int, file) -> Location:
    location = _get_own(location_id, user_id)
    location.image_url = save_image(file, "locations")
    db.session.commit()
    invalidate_rankings()
    return location


def list_favorites(user_id: int) -> list[Location]:
    locations = (
        Location.query.join(Favorite, Favorite.location_id == Location.id)
        .filter(Favorite.user_id == user_id)
        .order_by(Location.id.desc())
        .all()
    )
    attach_stats(locations, user_id)
    return locations

def attach_stats(locations: list[Location], user_id: int) -> list[Location]:
    """Dodaje svakoj lokaciji prosečnu ocenu, broj ocena i omiljenih, kao i ocenu i
    omiljenost za datog korisnika. Radi sa nekoliko upita za sve lokacije odjednom."""
    ids = [loc.id for loc in locations]
    ratings, favorites, my_ratings, my_favorites = {}, {}, {}, set()

    if ids:
        for loc_id, avg, count in (
            db.session.query(Rating.location_id, func.avg(Rating.value), func.count())
            .filter(Rating.location_id.in_(ids))
            .group_by(Rating.location_id)
        ):
            ratings[loc_id] = (round(float(avg), 2), count)
        for loc_id, count in (
            db.session.query(Favorite.location_id, func.count())
            .filter(Favorite.location_id.in_(ids))
            .group_by(Favorite.location_id)
        ):
            favorites[loc_id] = count
        my_ratings = dict(
            db.session.query(Rating.location_id, Rating.value).filter(
                Rating.user_id == user_id, Rating.location_id.in_(ids)
            )
        )
        my_favorites = {
            row[0]
            for row in db.session.query(Favorite.location_id).filter(
                Favorite.user_id == user_id, Favorite.location_id.in_(ids)
            )
        }

    for loc in locations:
        loc.average_rating, loc.ratings_count = ratings.get(loc.id, (None, 0))
        loc.favorites_count = favorites.get(loc.id, 0)
        loc.my_rating = my_ratings.get(loc.id)
        loc.is_favorite = loc.id in my_favorites
    return locations