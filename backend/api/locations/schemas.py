from marshmallow import EXCLUDE, Schema, ValidationError, fields, pre_load, validate

from backend.domain import Difficulty

ALLOWED_TAGS = ["noćni ribolov", "besplatno", "pogodno za decu", "potrebna dozvola"]


def _text(max_length: int, min_length: int = 1) -> fields.String:
    return fields.String(required=True, validate=validate.Length(min=min_length, max=max_length))


class LocationInSchema(Schema):
    """Šta klijent šalje pri dodavanju i izmeni lokacije."""

    class Meta:
        unknown = EXCLUDE

    name = _text(150, min_length=2)
    latitude = fields.Float(required=True, validate=validate.Range(min=-90, max=90))
    longitude = fields.Float(required=True, validate=validate.Range(min=-180, max=180))
    water_type = _text(30, min_length=2)
    target_fish = fields.List(
        fields.String(validate=validate.Length(min=2, max=80)),
        required=True,
        validate=validate.Length(min=1, max=20),
    )
    season = _text(50)
    time_of_day = _text(50)
    duration = _text(50)
    difficulty = fields.String(
        required=True, validate=validate.OneOf([d.value for d in Difficulty])
    )
    anglers_count = fields.Integer(
        required=True, strict=True, validate=validate.Range(min=1, max=100)
    )
    equipment = _text(2000)
    technique = _text(2000)
    tags = fields.List(
        fields.String(validate=validate.OneOf(ALLOWED_TAGS)), load_default=list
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
        return {k: v.strip() if isinstance(v, str) else v for k, v in data.items()}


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

    value = fields.Integer(required=True, strict=True, validate=validate.Range(min=1, max=5))


location_in = LocationInSchema()
location_out = LocationOutSchema()
locations_out = LocationOutSchema(many=True)
rating_in = RatingInSchema()