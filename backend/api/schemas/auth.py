import re
from datetime import date

from marshmallow import RAISE, Schema, ValidationError, fields, pre_load, validate, validates

from backend.domain import Gender

REQUIRED = {"required": "Polje je obavezno.", "null": "Polje je obavezno."}
INVALID = "Neispravna vrednost."

NAME_RE = re.compile(r"^[^\W\d_]+(?:[ '\-][^\W\d_]+)*$")

STRIP_FIELDS = ("first_name", "last_name", "email", "country", "street", "street_number")


def _name(max_len: int = 50) -> fields.String:
    return fields.String(
        required=True,
        error_messages={**REQUIRED, "invalid": INVALID},
        validate=[
            validate.Length(min=2, max=max_len, error=f"Dozvoljeno je 2 do {max_len} karaktera."),
            validate.Regexp(NAME_RE, error="Dozvoljena su samo slova, razmak, apostrof i crtica."),
        ],
    )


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


class RegisterSchema(Schema):
    class Meta:
        unknown = RAISE

    error_messages = {"unknown": "Nepoznato polje."}

    first_name = _name()
    last_name = _name()
    email = fields.Email(
        required=True,
        error_messages={**REQUIRED, "invalid": "Neispravan imejl."},
        validate=validate.Length(max=120, error="Imejl može imati najviše 120 karaktera."),
    )
    password = fields.String(
        required=True,
        load_only=True,
        error_messages={**REQUIRED, "invalid": INVALID},
        validate=validate_password,
    )
    birth_date = fields.Date(
        required=True,
        error_messages={**REQUIRED, "invalid": "Datum mora biti u formatu GGGG-MM-DD."},
    )
    gender = fields.String(
        required=True,
        error_messages={**REQUIRED, "invalid": INVALID},
        validate=validate.OneOf(
            [g.value for g in Gender], error="Dozvoljene vrednosti: male, female, other."
        ),
    )
    country = fields.String(
        required=True,
        error_messages={**REQUIRED, "invalid": INVALID},
        validate=validate.Length(min=2, max=60, error="Dozvoljeno je 2 do 60 karaktera."),
    )
    street = fields.String(
        required=True,
        error_messages={**REQUIRED, "invalid": INVALID},
        validate=validate.Length(min=1, max=100, error="Dozvoljeno je 1 do 100 karaktera."),
    )
    street_number = fields.String(
        required=True,
        error_messages={**REQUIRED, "invalid": INVALID},
        validate=validate.Length(min=1, max=20, error="Dozvoljeno je 1 do 20 karaktera."),
    )

    @pre_load
    def normalize(self, data, **kwargs):
        data = dict(data)
        for key in STRIP_FIELDS:
            if isinstance(data.get(key), str):
                data[key] = data[key].strip()
        if isinstance(data.get("email"), str):
            data["email"] = data["email"].lower()
        return data

    @validates("birth_date")
    def validate_birth_date(self, value: date, **kwargs) -> None:
        today = date.today()
        if value > today:
            raise ValidationError("Datum rođenja ne može biti u budućnosti.")
        if value.year < today.year - 120:
            raise ValidationError("Datum rođenja nije realan.")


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
