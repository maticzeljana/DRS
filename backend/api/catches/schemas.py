from datetime import date, timedelta

from marshmallow import Schema, ValidationError, fields, pre_load, validate, validates

# Tolerancija od jednog dana: korisnik bira datum po svom lokalnom vremenu, a server
# (npr. u Docker kontejneru na UTC-u) može biti dan iza. Bez ovoga bi se oko ponoći
# odbio današnji datum. Pravu proveru "ne u budućnosti" radi forma po lokalnom vremenu.
FUTURE_TOLERANCE = timedelta(days=1)


class CatchInSchema(Schema):
    """Šta klijent šalje pri unosu i izmeni ulova."""

    species = fields.String(required=True, validate=validate.Length(min=2, max=80))
    weight_kg = fields.Float(required=True, validate=validate.Range(min=0, max=500, min_inclusive=False))
    length_cm = fields.Float(required=True, validate=validate.Range(min=0, max=1000, min_inclusive=False))
    caught_on = fields.Date(required=True)

    @pre_load
    def _strip_strings(self, data, **_kwargs):
        # Razmaci na početku i kraju se uklanjaju PRE provere dužine,
        # pa vrsta od samih razmaka postaje "" i ne prolazi (min 2 znaka).
        if not isinstance(data, dict):
            return data
        return {k: v.strip() if isinstance(v, str) else v for k, v in data.items()}

    @validates("caught_on")
    def _not_in_future(self, value: date, **_kwargs):
        if value > date.today() + FUTURE_TOLERANCE:
            raise ValidationError("Datum ulova ne može biti u budućnosti.")


class CatchOutSchema(Schema):
    """Šta server vraća klijentu."""

    id = fields.Integer()
    user_id = fields.Integer()
    location_id = fields.Integer()
    species = fields.String()
    weight_kg = fields.Float()
    length_cm = fields.Float()
    caught_on = fields.Date()
    image_url = fields.String(allow_none=True)
    created_at = fields.DateTime()


catch_in = CatchInSchema()
catch_out = CatchOutSchema()
catches_out = CatchOutSchema(many=True)
