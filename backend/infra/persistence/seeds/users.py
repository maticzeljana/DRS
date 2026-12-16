import os
from datetime import date

from backend.bootstrap.extensions import db
from backend.domain import Gender, UserRole
from backend.infra.persistence.models import User
from backend.infra.security.passwords import hash_password

ORDER = 0

SEED_USERS = [
    ("admin@fishing.local", "Admin", "Adminović", UserRole.ADMIN, date(1985, 3, 14)),
    ("author@fishing.local", "Autor", "Autorić", UserRole.AUTHOR, date(1990, 7, 2)),
    ("angler@fishing.local", "Ribolovac", "Ribić", UserRole.ANGLER, date(1995, 11, 23)),
]


def seed() -> None:
    password = os.getenv("SEED_PASSWORD", "Test1234!")
    for email, first_name, last_name, role, birth_date in SEED_USERS:
        if User.query.filter_by(email=email).first():
            continue
        db.session.add(
            User(
                first_name=first_name,
                last_name=last_name,
                email=email,
                password_hash=hash_password(password),
                birth_date=birth_date,
                gender=Gender.OTHER.value,
                country="Srbija",
                street="Bulevar kralja Aleksandra",
                street_number="1",
                role=role,
            )
        )
