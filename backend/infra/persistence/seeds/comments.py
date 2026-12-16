from sqlalchemy import text

from backend.bootstrap.extensions import db
from backend.infra.persistence.models import User
from backend.infra.persistence.models.comment import Comment

ORDER = 30  # posle korisnika (0) i lokacija (10)

# (imejl, naziv lokacije, naslov, tekst)
SEED_COMMENTS = [
    ("angler@fishing.local", "Dunav kod Banatske Palanke", "Som iz snova",
     "Na zori sam izvukao soma od 18 kg. Preporuka: bojli i strpljenje."),
    ("admin@fishing.local", "Dunav kod Banatske Palanke", "Obavezna dozvola",
     "Pre dolaska kupite dozvolu, kontrola je česta."),
    ("angler@fishing.local", "Palićko jezero", "Super za decu",
     "Plitko uz obalu, deverika radi na kukuruz."),
    ("angler@fishing.local", "Srebrno jezero", "Smuđ na vobler",
     "Ivica trske ujutru, smuđ od 2,7 kg."),
]


def _location_id(name: str) -> int | None:
    return db.session.execute(
        text("SELECT id FROM locations WHERE name = :name"), {"name": name}
    ).scalar()


def seed() -> None:
    # Seed ubacuje direktno u bazu, bez slanja imejla autoru
    for email, location_name, title, body in SEED_COMMENTS:
        user = User.query.filter_by(email=email).first()
        location_id = _location_id(location_name)
        if user is None or location_id is None:
            continue
        if Comment.query.filter_by(user_id=user.id, location_id=location_id, title=title).first():
            continue
        db.session.add(Comment(user_id=user.id, location_id=location_id, title=title, text=body))
