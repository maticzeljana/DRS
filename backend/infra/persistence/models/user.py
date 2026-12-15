from datetime import datetime, timezone

from sqlalchemy.orm import validates

from backend.bootstrap.extensions import db
from backend.domain import UserRole


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    birth_date = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(20), nullable=False)
    country = db.Column(db.String(60), nullable=False)
    street = db.Column(db.String(100), nullable=False)
    street_number = db.Column(db.String(20), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=UserRole.ANGLER.value)
    image_url = db.Column(db.String(500), nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    @validates("role")
    def _validate_role(self, _key, value):
        return UserRole(value).value

    @validates("email")
    def _normalize_email(self, _key, value):
        return value.strip().lower()

    def has_role(self, *roles: UserRole) -> bool:
        return self.role in {UserRole(r).value for r in roles}

    def __repr__(self) -> str:
        return f"<User {self.id} {self.email} {self.role}>"
