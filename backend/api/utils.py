from flask import request
from marshmallow import Schema, ValidationError


def load_json(schema: Schema) -> dict:
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ValidationError("Telo zahteva mora biti JSON objekat.")
    return schema.load(payload)
