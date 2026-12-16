from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from marshmallow import ValidationError

from backend.services import comment_service
from backend.services.comment_service import CommentNotFound, LocationNotFound, NotCommentOwner

from .schemas import comment_in, comment_out, comments_out

comments_bp = Blueprint("comments", __name__)


def _current_user_id() -> int:
    return int(get_jwt_identity())


@comments_bp.errorhandler(ValidationError)
def _validation_error(e: ValidationError):
    return {"error": "Neispravni podaci.", "fields": e.messages}, 400


@comments_bp.errorhandler(LocationNotFound)
def _location_not_found(_e):
    return {"error": "Lokacija ne postoji."}, 404


@comments_bp.errorhandler(CommentNotFound)
def _not_found(_e):
    return {"error": "Komentar ne postoji."}, 404


@comments_bp.errorhandler(NotCommentOwner)
def _forbidden(_e):
    return {"error": "Možeš da obrišeš samo svoj komentar."}, 403


@comments_bp.get("/locations/<int:location_id>/comments")
@jwt_required()
def list_comments(location_id: int):
    return comments_out.dump(comment_service.list_for_location(location_id))


@comments_bp.post("/locations/<int:location_id>/comments")
@jwt_required()
def create_comment(location_id: int):
    data = comment_in.load(request.get_json(silent=True) or {})
    comment = comment_service.create(_current_user_id(), location_id, data)
    return comment_out.dump(comment), 201


@comments_bp.delete("/comments/<int:comment_id>")
@jwt_required()
def delete_comment(comment_id: int):
    comment_service.delete(comment_id, _current_user_id())
    return "", 204
