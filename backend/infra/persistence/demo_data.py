
import os
from datetime import date, timedelta

from sqlalchemy import select

from backend.bootstrap.extensions import db
from backend.domain import Difficulty, Gender, UserRole
from backend.infra.persistence.models import Location, User
from backend.infra.persistence.models.catch import Catch
from backend.infra.persistence.models.comment import Comment
from backend.infra.persistence.models.favorite import Favorite
from backend.infra.persistence.models.rating import Rating
from backend.infra.persistence.seeds import run_all_seeds
from backend.infra.security.passwords import hash_password
from backend.services.author_ranking_service import invalidate_rankings


USERS = [
    ("marko", "Marko", "Marković", UserRole.AUTHOR),
    ("ivana", "Ivana", "Ilić", UserRole.AUTHOR),
    ("petar", "Petar", "Petrović", UserRole.ANGLER),
    ("sara", "Sara", "Savić", UserRole.ANGLER),
    ("luka", "Luka", "Lukić", UserRole.ANGLER),
]


LOCATIONS = [
    ("marko", "Tisa kod Titela", 45.2061, 20.2945, "reka", ["som", "smuđ"], Difficulty.INTERMEDIATE),
    ("marko", "Zvorničko jezero", 44.3660, 19.1090, "jezero", ["šaran", "štuka"], Difficulty.BEGINNER),
    ("marko", "Kanal DTD kod Vrbasa", 45.5710, 19.6430, "kanal", ["šaran", "babuška"], Difficulty.BEGINNER),
    ("ivana", "Perućac na Drini", 43.9520, 19.4250, "jezero", ["pastrmka", "klen"], Difficulty.ADVANCED),
    ("ivana", "Šljunčara Bela Crkva", 44.8970, 21.4170, "šljunčara", ["šaran", "amur"], Difficulty.BEGINNER),
]


FEEDBACK = [
    ("Tisa kod Titela", {"petar": 5, "sara": 5, "luka": 4}, ["petar", "sara"]),
    ("Zvorničko jezero", {"petar": 4, "luka": 5}, ["petar", "sara", "luka"]),
    ("Kanal DTD kod Vrbasa", {"sara": 3}, []),
    ("Perućac na Drini", {"petar": 5, "sara": 4, "luka": 5}, ["luka"]),
    ("Šljunčara Bela Crkva", {"luka": 3, "sara": 4}, ["sara"]),
]


CATCHES = [
    ("petar", "Tisa kod Titela", "som", 27.5, 168, 40),
    ("sara", "Tisa kod Titela", "smuđ", 3.4, 68, 12),
    ("luka", "Zvorničko jezero", "štuka", 7.2, 95, 25),
    ("petar", "Zvorničko jezero", "šaran", 9.8, 79, 8),
    ("sara", "Kanal DTD kod Vrbasa", "šaran", 2.2, 49, 60),
    ("luka", "Perućac na Drini", "pastrmka", 1.9, 54, 15),
    ("petar", "Šljunčara Bela Crkva", "šaran", 11.3, 84, 5),
]


COMMENTS = [
    ("petar", "Tisa kod Titela", "Odlično za soma", "Najbolje posle zalaska sunca."),
    ("sara", "Zvorničko jezero", "Lep prilaz", "Do obale se lako stiže i ima mesta za parking."),
    ("luka", "Perućac na Drini", "Za iskusne", "Ponesite čizme, obala je strma."),
]


def _email(tag: str) -> str:
    real = os.getenv("DEMO_EMAIL", "").strip()
    if "@" not in real:
        return f"{tag}@fishing.local"
    name, domain = real.split("@", 1)
    return f"{name}+{tag}@{domain}"


def _users() -> dict[str, User]:
    password = os.getenv("SEED_PASSWORD", "Test1234!")
    users = {}
    for tag, first_name, last_name, role in USERS:
        email = _email(tag)
        user = db.session.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                first_name=first_name, last_name=last_name, email=email,
                password_hash=hash_password(password), birth_date=date(1992, 4, 15),
                gender=Gender.OTHER.value, country="Srbija", street="Glavna",
                street_number="5", role=role,
            )
            db.session.add(user)
        users[tag] = user
    db.session.flush()
    return users


def _locations(users: dict[str, User]) -> dict[str, Location]:
    locations = {}
    for author, name, latitude, longitude, water_type, fish, difficulty in LOCATIONS:
        location = db.session.scalar(select(Location).where(Location.name == name))
        if location is None:
            location = Location(
                author_id=users[author].id, name=name, latitude=latitude, longitude=longitude,
                water_type=water_type, target_fish=fish, season="proleće-jesen",
                time_of_day="zora", duration="4-6 sati", difficulty=difficulty, anglers_count=2,
                equipment="Štap, mašinica i mamac za ciljnu ribu",
                technique="Dubinski ribolov uz prethodno hranjenje.", tags=["potrebna dozvola"],
            )
            db.session.add(location)
        locations[name] = location
    db.session.flush()
    return locations


def load_demo_data() -> None:
    run_all_seeds()
    users = _users()
    locations = _locations(users)

    for name, ratings, favorites in FEEDBACK:
        location_id = locations[name].id
        for who, value in ratings.items():
            if db.session.get(Rating, (users[who].id, location_id)) is None:
                db.session.add(Rating(user_id=users[who].id, location_id=location_id, value=value))
        for who in favorites:
            if db.session.get(Favorite, (users[who].id, location_id)) is None:
                db.session.add(Favorite(user_id=users[who].id, location_id=location_id))

    for who, name, species, weight, length, days_ago in CATCHES:
        key = dict(user_id=users[who].id, location_id=locations[name].id, species=species)
        if db.session.scalar(select(Catch.id).filter_by(**key)) is None:
            db.session.add(Catch(**key, weight_kg=weight, length_cm=length,
                                 caught_on=date.today() - timedelta(days=days_ago)))

    
    for who, name, title, body in COMMENTS:
        key = dict(user_id=users[who].id, location_id=locations[name].id, title=title)
        if db.session.scalar(select(Comment.id).filter_by(**key)) is None:
            db.session.add(Comment(**key, text=body))

    db.session.commit()
    invalidate_rankings()
