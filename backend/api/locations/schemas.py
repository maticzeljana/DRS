from marshmallow import EXCLUDE, Schema, ValidationError, fields, pre_load, validate

from backend.domain import Difficulty

ALLOWED_TAGS = ["noćni ribolov", "besplatno", "pogodno za decu", "potrebna dozvola"]


REQUIRED = "Polje je obavezno."
INVALID = "Neispravna vrednost."


def _messages(invalid: str = INVALID) -> dict:
    return {"required": REQUIRED, "null": REQUIRED, "invalid": invalid}


def _length(min_length: int, max_length: int) -> validate.Length:
    return validate.Length(
        min=min_length,
        max=max_length,
        error=f"Dozvoljeno je {min_length} do {max_length} karaktera.",
    )


def _text(max_length: int, min_length: int = 1) -> fields.String:
    return fields.String(
        required=True,
        error_messages=_messages(),
        validate=_length(min_length, max_length),
    )


def _coordinate(limit: int) -> fields.Float:
    return fields.Float(
        required=True,
        error_messages={**_messages("Mora biti broj."), "special": "Mora biti broj."},
        validate=validate.Range(
            min=-limit, max=limit, error=f"Dozvoljene vrednosti: od -{limit} do {limit}."
        ),
    )


class LocationInSchema(Schema):
    """Šta klijent šalje pri dodavanju i izmeni lokacije."""

    class Meta:
        unknown = EXCLUDE

    name = _text(150, min_length=2)
    latitude = _coordinate(90)
    longitude = _coordinate(180)
    water_type = _text(30, min_length=2)
    target_fish = fields.List(
        fields.String(error_messages=_messages(), validate=_length(2, 80)),
        required=True,
        error_messages=_messages(),
        validate=validate.Length(min=1, max=20, error="Navedite od 1 do 20 vrsta ribe."),
    )
    season = _text(50)
    time_of_day = _text(50)
    duration = _text(50)
    difficulty = fields.String(
        required=True,
        error_messages=_messages(),
        validate=validate.OneOf([d.value for d in Difficulty], error=INVALID),
    )
    anglers_count = fields.Integer(
        required=True,
        strict=True,
        error_messages=_messages("Mora biti ceo broj."),
        validate=validate.Range(min=1, max=100, error="Dozvoljene vrednosti: od 1 do 100."),
    )
    equipment = _text(2000)
    technique = _text(2000)
    tags = fields.List(
        fields.String(
            error_messages=_messages(),
            validate=validate.OneOf(ALLOWED_TAGS, error="Nepoznata oznaka."),
        ),
        load_default=list,
        error_messages=_messages(),
    )

    @pre_load
    def strip_strings(self, data, **_kwargs):
        if not isinstance(data, dict):
            return data

        errors = {}
        for field_name in ("latitude", "longitude"):
            value = data.get(field_name)
            if field_name in data and (
                not isinstance(value, (int, float)) or isinstance(value, bool)
            ):
                errors[field_name] = ["Mora biti broj."]
        if errors:
            raise ValidationError(errors)

        # Razmaci na početku i kraju se uklanjaju pre provere dužine.
        data = {k: v.strip() if isinstance(v, str) else v for k, v in data.items()}
        # Isto i za stavke liste, da vrsta ribe od samih razmaka ne prođe.
        if isinstance(data.get("target_fish"), list):
            data["target_fish"] = [
                v.strip() if isinstance(v, str) else v for v in data["target_fish"]
            ]
        return data


class LocationOutSchema(Schema):
    """Šta server vraća klijentu."""

    id = fields.Integer()
    author_id = fields.Integer()
    author_name = fields.Function(lambda loc: f"{loc.author.first_name} {loc.author.last_name}")
    name = fields.String()
    latitude = fields.Float()
    longitude = fields.Float()
    water_type = fields.String()
    target_fish = fields.List(fields.String())
    season = fields.String()
    time_of_day = fields.String()
    duration = fields.String()
    difficulty = fields.String()
    anglers_count = fields.Integer()
    equipment = fields.String()
    technique = fields.String()
    image_url = fields.String(allow_none=True)
    tags = fields.List(fields.String())
    # Statistika (puni je location_service.attach_stats)
    average_rating = fields.Float(allow_none=True)
    ratings_count = fields.Integer()
    favorites_count = fields.Integer()
    my_rating = fields.Integer(allow_none=True)
    is_favorite = fields.Boolean()


class RatingInSchema(Schema):
    """Ocena koju klijent šalje: ceo broj od 1 do 5."""

    class Meta:
        unknown = EXCLUDE

    value = fields.Integer(
        required=True,
        strict=True,
        error_messages=_messages("Mora biti ceo broj."),
        validate=validate.Range(min=1, max=5, error="Ocena mora biti od 1 do 5."),
    )


location_in = LocationInSchema()
location_out = LocationOutSchema()
locations_out = LocationOutSchema(many=True)
rating_in = RatingInSchema()