from backend.bootstrap.extensions import db
from backend.domain import Difficulty
from backend.infra.persistence.models import Location, User

ORDER = 10  # izvršava se posle seed-a korisnika (ORDER = 0)

SEED_LOCATIONS = [
    dict(
        name="Dunav kod Banatske Palanke",
        latitude=44.8167, longitude=21.3333,
        water_type="reka", target_fish=["som", "šaran"],
        season="proleće-jesen", time_of_day="zora",
        duration="4-6 sati", difficulty=Difficulty.INTERMEDIATE,
        anglers_count=2,
        equipment="Teži štap, bojlsi, olovo 120 g",
        technique="Dno, hranjenje mestimično, strpljenje.",
        tags=["potrebna dozvola"],
    ),
    dict(
        name="Palićko jezero",
        latitude=46.1000, longitude=19.7667,
        water_type="jezero", target_fish=["šaran", "deverika"],
        season="leto", time_of_day="veče",
        duration="3-4 sata", difficulty=Difficulty.BEGINNER,
        anglers_count=3,
        equipment="Laki štap, kukuruz, crvi",
        technique="Plovak, plitka voda uz obalu.",
        tags=["pogodno za decu"],
    ),
    dict(
        name="Srebrno jezero",
        latitude=44.7667, longitude=21.5167,
        water_type="jezero", target_fish=["smuđ", "štuka"],
        season="jesen", time_of_day="zora",
        duration="5-7 sati", difficulty=Difficulty.ADVANCED,
        anglers_count=2,
        equipment="Spining štap, vobleri, silikonski mamci",
        technique="Spining uz ivicu trske.",
        tags=["noćni ribolov", "potrebna dozvola"],
    ),
]


def seed() -> None:
    author = User.query.filter_by(email="author@fishing.local").first()
    if author is None:
        raise RuntimeError("Prvo mora da postoji author@fishing.local (seed korisnika).")

    for data in SEED_LOCATIONS:
        if Location.query.filter_by(name=data["name"], author_id=author.id).first():
            continue
        db.session.add(Location(author_id=author.id, **data))