from sqlalchemy import text

from backend.bootstrap.extensions import db
from backend.infra.persistence.models import User
from backend.infra.persistence.models.favorite import Favorite
from backend.infra.persistence.models.rating import Rating

ORDER = 40  


SEED_RATINGS = [
    ("angler@fishing.local", "Dunav kod Banatske Palanke", 5),
    ("admin@fishing.local", "Dunav kod Banatske Palanke", 4),
    ("angler@fishing.local", "Palićko jezero", 4),
    ("admin@fishing.local", "Srebrno jezero", 3),
]


SEED_FAVORITES = [
    ("angler@fishing.local", "Dunav kod Banatske Palanke"),
    ("angler@fishing.local", "Palićko jezero"),
    ("admin@fishing.local", "Dunav kod Banatske Palanke"),
]


def _location_id(name: str) -> int | None:
    return db.session.execute(
        text("SELECT id FROM locations WHERE name = :name"), {"name": name}
    ).scalar()


def _user_id(email: str) -> int | None:
    user = User.query.filter_by(email=email).first()
    return user.id if user else None


def seed() -> None:
    for email, location_name, value in SEED_RATINGS:
        user_id, location_id = _user_id(email), _location_id(location_name)
        if user_id is None or location_id is None:
            continue
        if db.session.get(Rating, (user_id, location_id)) is None:
            db.session.add(Rating(user_id=user_id, location_id=location_id, value=value))

    for email, location_name in SEED_FAVORITES:
        user_id, location_id = _user_id(email), _location_id(location_name)
        if user_id is None or location_id is None:
            continue
        if db.session.get(Favorite, (user_id, location_id)) is None:
            db.session.add(Favorite(user_id=user_id, location_id=location_id))