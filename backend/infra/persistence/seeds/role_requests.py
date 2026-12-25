"""Poseban ribolovac sa odbijenim i ponovljenim zahtevom za ulogu autora."""
import os
from datetime import date, datetime, timedelta, timezone

from backend.bootstrap.extensions import db
from backend.domain import Gender, UserRole
from backend.domain.role_request_status import RoleRequestStatus
from backend.infra.persistence.models import User
from backend.infra.persistence.models.role_request import RoleRequest
from backend.infra.security.passwords import hash_password

ORDER = 50
EMAIL = "role.requests@fishing.local"


def seed() -> None:
    # Ne menjaj postojeći nalog niti vraćaj već obrađen zahtev na čekanje.
    if User.query.filter_by(email=EMAIL).first():
        return

    now = datetime.now(timezone.utc)
    angler = User(
        first_name="Milan",
        last_name="Jović",
        email=EMAIL,
        password_hash=hash_password(os.getenv("SEED_PASSWORD", "Test1234!")),
        birth_date=date(1994, 5, 12),
        gender=Gender.OTHER.value,
        country="Srbija",
        street="Dunavska",
        street_number="12",
        role=UserRole.ANGLER,
        created_at=now - timedelta(days=10),
    )
    db.session.add(angler)
    db.session.flush()

    db.session.add_all([
        RoleRequest(
            user_id=angler.id,
            status=RoleRequestStatus.REJECTED.value,
            reject_reason="Dopunite profil pre ponovnog podnošenja zahteva.",
            created_at=now - timedelta(days=7),
        ),
        RoleRequest(
            user_id=angler.id,
            status=RoleRequestStatus.PENDING.value,
            created_at=now,
        ),
    ])
