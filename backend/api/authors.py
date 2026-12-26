from flask import Blueprint
from flask_jwt_extended import get_jwt_identity, jwt_required
from marshmallow import Schema, fields

from backend.services import author_profile_service

from .locations.schemas import LocationOutSchema

authors_bp = Blueprint("authors", __name__, url_prefix="/authors")


class BiggestCatchSchema(Schema):
    species = fields.String()
    weight_kg = fields.Float()
    length_cm = fields.Float()
    caught_on = fields.Date()
    image_url = fields.String(allow_none=True)
    location_id = fields.Integer()
    location_name = fields.String()
    angler_name = fields.String()


class AuthorProfileSchema(Schema):

    id = fields.Integer()
    first_name = fields.String()
    last_name = fields.String()
    country = fields.String()
    image_url = fields.String(allow_none=True)
    joined_at = fields.DateTime()
    locations_count = fields.Integer()
    average_rating = fields.Float(allow_none=True)
    biggest_catch = fields.Nested(BiggestCatchSchema, allow_none=True)
    locations = fields.List(fields.Nested(LocationOutSchema))


author_profile_out = AuthorProfileSchema()


@authors_bp.get("/<int:author_id>")
@jwt_required()
def get_author(author_id: int):
    profile = author_profile_service.get_profile(author_id, int(get_jwt_identity()))
    return author_profile_out.dump(profile)
