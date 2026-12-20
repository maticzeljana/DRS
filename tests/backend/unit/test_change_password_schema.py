import pytest
from marshmallow import ValidationError

from backend.api.schemas.auth import ChangePasswordSchema

schema = ChangePasswordSchema()


def errors_for(payload) -> dict:
    with pytest.raises(ValidationError) as exc:
        schema.load(payload)
    return exc.value.messages


def test_valid_payload_is_loaded():
    payload = {"current_password": "Staralozinka1", "new_password": "Novalozinka2"}
    assert schema.load(payload) == payload


def test_current_password_is_not_checked_against_the_policy():
    assert schema.load({"current_password": "abc", "new_password": "Novalozinka2"})


@pytest.mark.parametrize("field", ["current_password", "new_password"])
def test_both_fields_are_required(field):
    payload = {"current_password": "x", "new_password": "Novalozinka2"}
    del payload[field]
    assert field in errors_for(payload)


@pytest.mark.parametrize("new_password", ["Ab1", "samoslova", "12345678", "a1" * 65, ""])
def test_new_password_follows_the_registration_policy(new_password):
    assert "new_password" in errors_for({"current_password": "x", "new_password": new_password})


def test_new_password_limits():
    assert schema.load({"current_password": "x", "new_password": "Lozinka1"})
    assert schema.load({"current_password": "x", "new_password": "a1" * 64})


def test_passwords_are_not_modified():
    data = schema.load({"current_password": "  x  ", "new_password": "  Novalozinka2  "})
    assert data == {"current_password": "  x  ", "new_password": "  Novalozinka2  "}


@pytest.mark.parametrize("extra", ["email", "role", "password", "image_url"])
def test_unknown_fields_are_rejected(extra):
    payload = {"current_password": "x", "new_password": "Novalozinka2", extra: "y"}
    assert extra in errors_for(payload)


def test_passwords_are_never_dumped():
    assert schema.dump({"current_password": "x", "new_password": "y"}) == {}
