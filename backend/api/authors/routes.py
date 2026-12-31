from flask import Blueprint
from flask_jwt_extended import get_jwt_identity, jwt_required

from backend.api.authors.schemas import author_profile_out
from backend.services import author_profile_service

authors_bp = Blueprint("authors", __name__, url_prefix="/authors")


@authors_bp.get("/<int:author_id>")
@jwt_required()
def get_author(author_id: int):
    profile = author_profile_service.get_profile(author_id, int(get_jwt_identity()))
    return author_profile_out.dump(profile)
