import os
from datetime import date
from uuid import uuid4

import pytest
from flask import Flask
from sqlalchemy import delete

from backend.bootstrap.extensions import db
from backend.domain import Difficulty, UserRole
from backend.infra.persistence.models import Location, User
from backend.infra.persistence.models.rating import Rating
from backend.infra.persistence.models.favorite import Favorite
from backend.services.author_ranking_service import get_top_authors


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
        last_name="AutorTest",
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


def test_top_authors_uses_location_means_then_location_count(postgres_app):
    unique_id = uuid4().hex

    with postgres_app.app_context():
        ana = _user(unique_id, "Ana")
        marko = _user(unique_id, "Marko")
        petar = _user(unique_id, "Petar")
        rater = _user(unique_id, "Rater", UserRole.ANGLER)
        db.session.add_all([ana, marko, petar, rater])
        db.session.flush()

        ana_one = _location(ana, "Ana 1")
        ana_two = _location(ana, "Ana 2")
        marko_location = _location(marko, "Marko 1")
        petar_location = _location(petar, "Petar 1")
        db.session.add_all([ana_one, ana_two, marko_location, petar_location])
        db.session.flush()

        db.session.add_all([
            Rating(user_id=rater.id, location_id=ana_one.id, value=5),
            Rating(user_id=rater.id, location_id=ana_two.id, value=3),
            Rating(user_id=rater.id, location_id=marko_location.id, value=4),
            Rating(user_id=rater.id, location_id=petar_location.id, value=4),
        ])
        db.session.commit()
        ana_id = ana.id
        marko_id = marko.id
        petar_id = petar.id

        result = get_top_authors(5)

    assert [row["author_id"] for row in result] == [ana_id, marko_id, petar_id]
    assert result[0]["average_rating"] == 4.0
    assert result[0]["rated_locations"] == 2
