from datetime import date

import pytest

from backend.domain import UserRole
from backend.infra.persistence.models import User


def make_user(**override):
    data = dict(
        first_name="Ana",
        last_name="Anić",
        email="ana@example.com",
        password_hash="x",
        birth_date=date(2000, 1, 1),
        gender="female",
        country="Srbija",
        street="Ulica",
        street_number="1",
    )
    data.update(override)
    return User(**data)


def test_tablename_is_users():
    assert User.__tablename__ == "users"


def test_role_accepts_enum_and_plain_valid_string():
    assert make_user(role=UserRole.AUTHOR).role == "author"
    assert make_user(role="admin").role == "admin"


def test_role_rejects_typo():
    with pytest.raises(ValueError):
        make_user(role="autor")


def test_email_is_normalized():
    assert make_user(email="  Ana@Example.COM ").email == "ana@example.com"


def test_has_role():
    user = make_user(role=UserRole.AUTHOR)
    assert user.has_role(UserRole.AUTHOR)
    assert user.has_role(UserRole.ADMIN, UserRole.AUTHOR)
    assert not user.has_role(UserRole.ADMIN)


def test_role_column_is_plain_string_not_native_enum():
    column = User.__table__.c.role
    assert column.type.length == 20
    assert column.type.__class__.__name__ == "String"
