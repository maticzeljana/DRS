import pytest
from marshmallow import ValidationError

from backend.api.schemas.auth import LoginSchema

schema = LoginSchema()


def errors_for(payload) -> dict:
    with pytest.raises(ValidationError) as exc:
        schema.load(payload)
    return exc.value.messages


def test_valid_payload_is_loaded():
    assert schema.load({"email": "ana@example.com", "password": "Lozinka123"}) == {
        "email": "ana@example.com",
        "password": "Lozinka123",
    }


def test_email_is_trimmed_and_lowercased():
    data = schema.load({"email": "  Ana@Example.COM ", "password": "x"})
    assert data["email"] == "ana@example.com"


def test_password_is_not_modified():
    assert schema.load({"email": "a@b.com", "password": "  razmaci  "})["password"] == "  razmaci  "


def test_login_does_not_enforce_password_policy():
    # Pravilo za lozinku važi pri registraciji; pri prijavi se ne otkriva.
    assert schema.load({"email": "a@b.com", "password": "abc"})["password"] == "abc"


@pytest.mark.parametrize("field", ["email", "password"])
def test_fields_are_required(field):
    payload = {"email": "a@b.com", "password": "x"}
    del payload[field]
    assert field in errors_for(payload)


@pytest.mark.parametrize("email", ["nije-imejl", "a@", "", None])
def test_invalid_email(email):
    assert "email" in errors_for({"email": email, "password": "x"})


@pytest.mark.parametrize("password", ["", "x" * 129, None, 123])
def test_invalid_password(password):
    assert "password" in errors_for({"email": "a@b.com", "password": password})


def test_unknown_fields_are_rejected():
    assert "role" in errors_for({"email": "a@b.com", "password": "x", "role": "admin"})


def test_password_is_never_dumped():
    assert "password" not in schema.dump({"email": "a@b.com", "password": "x"})
