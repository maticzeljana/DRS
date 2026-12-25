from sqlalchemy import func, select

from backend.bootstrap.extensions import db
from backend.domain import UserRole
from backend.infra.persistence.models import Location, User


def get_statistics() -> dict:
    by_role = dict(
        db.session.execute(select(User.role, func.count()).group_by(User.role)).all()
    )
    authors = by_role.get(UserRole.AUTHOR, 0)
    anglers = by_role.get(UserRole.ANGLER, 0)
    return {
        "users": authors + anglers,
        "authors": authors,
        "anglers": anglers,
        "locations": db.session.scalar(select(func.count()).select_from(Location)),
    }