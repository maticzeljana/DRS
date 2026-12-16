from datetime import date

from marshmallow import Schema, ValidationError, fields, validate, validates


class CatchInSchema(Schema):
    """Šta klijent šalje pri unosu i izmeni ulova."""

    species = fields.String(required=True, validate=validate.Length(min=2, max=80))
    weight_kg = fields.Float(required=True, validate=validate.Range(min=0, max=500, min_inclusive=False))
    length_cm = fields.Float(required=True, validate=validate.Range(min=0, max=1000, min_inclusive=False))
    caught_on = fields.Date(required=True)

    @validates("caught_on")
    def _not_in_future(self, value: date, **_kwargs):
        if value > date.today():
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
catch_in_partial = CatchInSchema(partial=True)
catch_out = CatchOutSchema()
catches_out = CatchOutSchema(many=True)
