from datetime import date

from sqlalchemy import text

from backend.bootstrap.extensions import db
from backend.infra.persistence.models import User
from backend.infra.persistence.models.catch import Catch

ORDER = 20  # posle korisnika (0) i lokacija (10)

# (imejl, naziv lokacije, vrsta, kg, cm, datum)
SEED_CATCHES = [
    ("angler@fishing.local", "Dunav kod Banatske Palanke", "som", 18.4, 152, date(2026, 9, 14)),
    ("angler@fishing.local", "Dunav kod Banatske Palanke", "šaran", 6.2, 68, date(2026, 10, 2)),
    ("author@fishing.local", "Dunav kod Banatske Palanke", "šaran", 4.8, 61, date(2026, 8, 21)),
    ("angler@fishing.local", "Palićko jezero", "deverika", 1.3, 42, date(2026, 7, 5)),
    ("author@fishing.local", "Palićko jezero", "šaran", 3.1, 55, date(2026, 6, 18)),
    ("angler@fishing.local", "Srebrno jezero", "smuđ", 2.7, 63, date(2026, 10, 25)),
    ("admin@fishing.local", "Srebrno jezero", "štuka", 5.9, 88, date(2026, 11, 8)),
]


def _location_id(name: str) -> int | None:
    # Lokaciju tražimo po nazivu, bez uvoza Jovaninog modela
    return db.session.execute(
        text("SELECT id FROM locations WHERE name = :name"), {"name": name}
    ).scalar()


def seed() -> None:
    for email, location_name, species, kg, cm, caught_on in SEED_CATCHES:
        user = User.query.filter_by(email=email).first()
        location_id = _location_id(location_name)
        if user is None or location_id is None:
            continue
        exists = Catch.query.filter_by(
            user_id=user.id, location_id=location_id, species=species, caught_on=caught_on
        ).first()
        if exists:
            continue
        db.session.add(
            Catch(
                user_id=user.id,
                location_id=location_id,
                species=species,
                weight_kg=kg,
                length_cm=cm,
                caught_on=caught_on,
            )
        )
