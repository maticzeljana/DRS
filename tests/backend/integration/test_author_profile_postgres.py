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
from backend.infra.persistence.models.catch import Catch
from backend.infra.persistence.models.favorite import Favorite
from backend.services.author_profile_service import get_profile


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
        db.session.execute(delete(Catch))
        db.session.execute(delete(Rating))
        db.session.execute(delete(Favorite))
        db.session.execute(delete(Location))
        db.session.execute(delete(User))
        db.session.commit()

    yield app

    with app.app_context():
        db.session.remove()
        db.session.execute(delete(Catch))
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


def _catch(user, location, species, weight, day):
    return Catch(
        user_id=user.id, location_id=location.id, species=species,
        weight_kg=weight, length_cm=50.0, caught_on=date(2026, 5, day),
    )


def test_profile_counts_only_the_authors_locations(postgres_app):
    unique_id = uuid4().hex

    with postgres_app.app_context():
        ana = _user(unique_id, "Ana")
        marko = _user(unique_id, "Marko")
        angler = _user(unique_id, "Pera", UserRole.ANGLER)
        db.session.add_all([ana, marko, angler])
        db.session.flush()
        first, second = _location(ana, "Ana 1"), _location(ana, "Ana 2")
        other = _location(marko, "Marko 1")
        db.session.add_all([first, second, other])
        db.session.flush()
        db.session.add_all([
            Rating(user_id=angler.id, location_id=first.id, value=5),
            Rating(user_id=angler.id, location_id=second.id, value=2),
            _catch(angler, first, "Som", 12.0, 2),
            _catch(angler, second, "Štuka", 12.0, 1),  # ista težina, raniji ulov
            _catch(angler, other, "Som", 40.0, 3),  # tuđa lokacija
        ])
        db.session.commit()

        profile = get_profile(ana.id, angler.id)

        assert profile["locations_count"] == 2
        assert [loc.name for loc in profile["locations"]] == ["Ana 2", "Ana 1"]
        assert profile["average_rating"] == 3.5
        assert profile["biggest_catch"]["species"] == "Štuka"
        assert profile["biggest_catch"]["location_name"] == "Ana 2"
