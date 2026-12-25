import os
from datetime import date
from uuid import uuid4

import pytest
from flask import Flask
from sqlalchemy import delete

from backend.bootstrap.extensions import db
from backend.domain import Difficulty, UserRole
from backend.infra.persistence.models import Location, User
from backend.infra.persistence.models.favorite import Favorite
from backend.infra.persistence.models.rating import Rating
from backend.services.popular_location_service import get_popular_locations


POSTGRES_URL = os.getenv("DRS_TEST_POSTGRES_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Requires an explicitly configured PostgreSQL test database.",
)


@pytest.fixture
def postgres_app():
    app = Flask(__name__)
    app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI=POSTGRES_URL,
    )
    db.init_app(app)

    with app.app_context():
        assert db.engine.dialect.name == "postgresql"
        db.session.execute(delete(Rating))
        db.session.execute(delete(Favorite))
        db.session.execute(delete(Location))
        db.session.execute(delete(User))
        db.session.commit()

    yield app

    with app.app_context():
        db.session.remove()
        db.session.execute(delete(Rating))
        db.session.execute(delete(Favorite))
        db.session.execute(delete(Location))
        db.session.execute(delete(User))
        db.session.commit()
        db.engine.dispose()


def _user(unique_id: str, name: str, role: UserRole = UserRole.AUTHOR) -> User:
    return User(
        first_name=name,
        last_name="LokacijaTest",
        email=f"{name}-{unique_id}@example.invalid",
        password_hash="test-password-hash",
        birth_date=date(2000, 1, 1),
        gender="female",
        country="Srbija",
        street="Test ulica",
        street_number="1",
        role=role.value,
    )


def _location(author: User, name: str) -> Location:
    return Location(
        author=author,
        name=name,
        latitude=45.0,
        longitude=20.0,
        water_type="reka",
        target_fish=["som"],
        season="leto",
        time_of_day="zora",
        duration="3 sata",
        difficulty=Difficulty.BEGINNER.value,
        anglers_count=2,
        equipment="Stap",
        technique="Plovak",
        tags=[],
    )


def test_popular_locations_orders_by_average_then_favorites(postgres_app):
    unique_id = uuid4().hex

    with postgres_app.app_context():
        author = _user(unique_id, "Autor")
        rater_one = _user(unique_id, "Rater1", UserRole.ANGLER)
        rater_two = _user(unique_id, "Rater2", UserRole.ANGLER)
        rater_three = _user(unique_id, "Rater3", UserRole.ANGLER)
        db.session.add_all([author, rater_one, rater_two, rater_three])
        db.session.flush()

        high = _location(author, "Visoka ocena")
        favorite = _location(author, "Vise omiljenih")
        only_favorite = _location(author, "Samo omiljena")
        db.session.add_all([high, favorite, only_favorite])
        db.session.flush()

        db.session.add_all([
            Rating(user_id=rater_one.id, location_id=high.id, value=5),
            Rating(user_id=rater_two.id, location_id=high.id, value=5),
            Rating(user_id=rater_one.id, location_id=favorite.id, value=4),
            Favorite(user_id=rater_one.id, location_id=high.id),
            Favorite(user_id=rater_two.id, location_id=high.id),
            Favorite(user_id=rater_three.id, location_id=high.id),
            Favorite(user_id=rater_one.id, location_id=favorite.id),
            Favorite(user_id=rater_two.id, location_id=favorite.id),
            Favorite(user_id=rater_one.id, location_id=only_favorite.id),
        ])
        db.session.commit()

        result = get_popular_locations(10)

    assert [row["name"] for row in result[:2]] == ["Visoka ocena", "Vise omiljenih"]
    assert result[0]["average_rating"] == 5.0
    assert result[0]["ratings_count"] == 2
    assert result[0]["favorites_count"] == 3
    assert result[2]["average_rating"] is None
    assert result[2]["favorites_count"] == 1
