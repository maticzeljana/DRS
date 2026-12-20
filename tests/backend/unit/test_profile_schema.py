from datetime import date, timedelta

import pytest
from marshmallow import ValidationError

from backend.api.schemas.profile import ProfileSchema

schema = ProfileSchema()


def valid(**override):
    data = {
        "first_name": "Željana", "last_name": "Đurđević", "email": "zeljana@example.com",
        "birth_date": "1999-05-17", "gender": "female", "country": "Srbija",
        "street": "Njegoševa", "street_number": "12a",
    }
    data.update(override)
    return data


def errors_for(payload) -> dict:
    with pytest.raises(ValidationError) as exc:
        schema.load(payload)
    return exc.value.messages


def test_valid_payload_is_loaded():
    data = schema.load(valid())
    assert data["birth_date"] == date(1999, 5, 17)
    assert set(data) == {"first_name", "last_name", "email", "birth_date", "gender",
                         "country", "street", "street_number"}


def test_email_and_text_fields_are_normalized():
    data = schema.load(valid(email="  Zeljana@Example.COM ", street="  Ulica  ", first_name=" Ana "))
    assert (data["email"], data["street"], data["first_name"]) == ("zeljana@example.com", "Ulica", "Ana")


@pytest.mark.parametrize("field", ["first_name", "last_name", "email", "birth_date", "gender",
                                   "country", "street", "street_number"])
def test_put_requires_every_field(field):
    payload = valid()
    del payload[field]
    assert field in errors_for(payload)


@pytest.mark.parametrize("field", ["role", "image_url", "password", "id", "created_at", "email_verified"])
def test_fields_a_user_must_not_set_are_rejected(field):
    assert field in errors_for(valid(**{field: "admin"}))


@pytest.mark.parametrize("field,value", [
    ("first_name", "A"), ("first_name", "Ana1"), ("last_name", "x" * 51), ("email", "nije-imejl"),
    ("gender", "xyz"), ("country", "A"), ("street", ""), ("street_number", "9" * 21),
    ("birth_date", "17.05.1999"), ("birth_date", "2999-01-01"), ("birth_date", "1800-01-01"),
])
def test_same_rules_as_registration(field, value):
    assert field in errors_for(valid(**{field: value}))


def test_birth_date_today_is_ok_and_tomorrow_is_not():
    assert schema.load(valid(birth_date=date.today().isoformat()))
    assert "birth_date" in errors_for(valid(birth_date=(date.today() + timedelta(days=1)).isoformat()))
