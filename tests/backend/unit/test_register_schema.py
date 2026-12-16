from datetime import date, timedelta

import pytest
from marshmallow import ValidationError

from backend.api.schemas.auth import RegisterSchema

schema = RegisterSchema()


def valid(**override):
    data = {
        "first_name": "Željana",
        "last_name": "Đurđević",
        "email": "zeljana@example.com",
        "password": "Lozinka123",
        "birth_date": "1999-05-17",
        "gender": "female",
        "country": "Srbija",
        "street": "Njegoševa",
        "street_number": "12a",
    }
    data.update(override)
    return data


def errors_for(payload) -> dict:
    with pytest.raises(ValidationError) as exc:
        schema.load(payload)
    return exc.value.messages


def test_valid_payload_is_loaded_and_date_parsed():
    data = schema.load(valid())
    assert data["birth_date"] == date(1999, 5, 17)
    assert data["first_name"] == "Željana"


def test_email_is_trimmed_and_lowercased():
    assert schema.load(valid(email="  Zeljana@Example.COM "))["email"] == "zeljana@example.com"


def test_text_fields_are_trimmed():
    data = schema.load(valid(first_name="  Ana ", street="  Ulica  ", country=" Srbija "))
    assert (data["first_name"], data["street"], data["country"]) == ("Ana", "Ulica", "Srbija")


@pytest.mark.parametrize("name", ["Željana", "Đorđe", "Ana-Marija", "O'Brien", "Jovan Petar"])
def test_valid_names(name):
    assert schema.load(valid(first_name=name))["first_name"] == name


@pytest.mark.parametrize("name", ["A", "Ana123", "Ana_", "-Ana", "Ana--Ana", "x" * 51, "", "   "])
def test_invalid_names(name):
    assert "first_name" in errors_for(valid(first_name=name))


@pytest.mark.parametrize(
    "field",
    ["first_name", "last_name", "email", "password", "birth_date", "gender",
     "country", "street", "street_number"],
)
def test_every_field_is_required(field):
    payload = valid()
    del payload[field]
    assert field in errors_for(payload)


def test_null_values_are_rejected():
    assert "email" in errors_for(valid(email=None))


@pytest.mark.parametrize("email", ["nije-imejl", "a@", "@b.com", "a b@c.com", ""])
def test_invalid_email(email):
    assert "email" in errors_for(valid(email=email))


def test_email_max_length():
    long_email = "a" * 110 + "@example.com"
    assert "email" in errors_for(valid(email=long_email))


@pytest.mark.parametrize(
    "password,ok",
    [
        ("Lozinka1", True),        # tačno 8
        ("a1" * 64, True),         # tačno 128
        ("Lozink1", False),        # 7
        ("a1" * 64 + "a", False),  # 129
        ("samoslova", False),      # bez cifre
        ("12345678", False),       # bez slova
        ("", False),
    ],
)
def test_password_rules(password, ok):
    if ok:
        assert schema.load(valid(password=password))["password"] == password
    else:
        assert "password" in errors_for(valid(password=password))


def test_password_is_not_stripped():
    assert schema.load(valid(password="  Lozinka1  "))["password"] == "  Lozinka1  "


def test_password_is_never_dumped():
    assert "password" not in schema.dump({"password": "Lozinka123", "email": "a@b.com"})


@pytest.mark.parametrize("gender", ["male", "female", "other"])
def test_valid_gender(gender):
    assert schema.load(valid(gender=gender))["gender"] == gender


@pytest.mark.parametrize("gender", ["xyz", "drugo", "MALE", ""])
def test_invalid_gender(gender):
    assert "gender" in errors_for(valid(gender=gender))


def test_birth_date_today_is_ok_and_tomorrow_is_not():
    assert schema.load(valid(birth_date=date.today().isoformat()))
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    assert "birth_date" in errors_for(valid(birth_date=tomorrow))


def test_birth_date_120_years_limit():
    limit = date(date.today().year - 120, 1, 1).isoformat()
    too_old = date(date.today().year - 121, 12, 31).isoformat()
    assert schema.load(valid(birth_date=limit))
    assert "birth_date" in errors_for(valid(birth_date=too_old))


@pytest.mark.parametrize("value", ["17.05.1999", "1999/05/17", "nije datum", "1999-13-40", 123])
def test_birth_date_wrong_format(value):
    assert "birth_date" in errors_for(valid(birth_date=value))


@pytest.mark.parametrize("field,value", [("country", "A"), ("country", "x" * 61), ("street", ""),
                                         ("street", "x" * 101), ("street_number", ""),
                                         ("street_number", "9" * 21)])
def test_length_limits(field, value):
    assert field in errors_for(valid(**{field: value}))


def test_role_cannot_be_set_by_client():
    assert "role" in errors_for(valid(role="admin"))


def test_unknown_fields_are_rejected():
    assert "foo" in errors_for(valid(foo="bar"))


def test_non_string_values_are_rejected():
    assert "first_name" in errors_for(valid(first_name=123))


def test_all_errors_are_reported_at_once():
    messages = errors_for({})
    assert len(messages) == 9
