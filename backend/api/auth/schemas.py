from marshmallow import RAISE, Schema, ValidationError, fields, pre_load, validate

from backend.api.users.schemas import INVALID, REQUIRED, ProfileSchema


def validate_password(value: str) -> None:
    if (
        len(value) < 8
        or len(value) > 128
        or not any(c.isalpha() for c in value)
        or not any(c.isdigit() for c in value)
    ):
        raise ValidationError(
            "Lozinka mora imati 8 do 128 karaktera, bar jedno slovo i jednu cifru."
        )


class RegisterSchema(ProfileSchema):
    password = fields.String(
        required=True,
        load_only=True,
        error_messages={**REQUIRED, "invalid": INVALID},
        validate=validate_password,
    )


class LoginSchema(Schema):
    class Meta:
        unknown = RAISE

    error_messages = {"unknown": "Nepoznato polje."}
    email = fields.Email(
        required=True,
        error_messages={**REQUIRED, "invalid": "Neispravan imejl."},
        validate=validate.Length(max=120, error="Imejl može imati najviše 120 karaktera."),
    )
    password = fields.String(
        required=True,
        load_only=True,
        error_messages={**REQUIRED, "invalid": INVALID},
        validate=validate.Length(min=1, max=128, error="Lozinka može imati najviše 128 karaktera."),
    )

    @pre_load
    def normalize(self, data, **kwargs):
        data = dict(data)
        if isinstance(data.get("email"), str):
            data["email"] = data["email"].strip().lower()
        return data


class ChangePasswordSchema(Schema):
    class Meta:
        unknown = RAISE

    error_messages = {"unknown": "Nepoznato polje."}
    current_password = fields.String(
        required=True,
        load_only=True,
        error_messages={**REQUIRED, "invalid": INVALID},
        validate=validate.Length(min=1, max=128, error="Lozinka može imati najviše 128 karaktera."),
    )
    new_password = fields.String(
        required=True,
        load_only=True,
        error_messages={**REQUIRED, "invalid": INVALID},
        validate=validate_password,
    )
