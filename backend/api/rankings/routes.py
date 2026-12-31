
from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from backend.services import author_ranking_service, popular_location_service

DEFAULT_LIMIT = 5
DEFAULT_LOCATIONS_LIMIT = 10
MAX_LIMIT = 50

rankings_bp = Blueprint("rankings", __name__)


def _limit(default: int = DEFAULT_LIMIT) -> int | None:
    """Parametar ?limit=, ili None ako nije ceo broj od 1 do MAX_LIMIT."""
    raw = request.args.get("limit", str(default))
    if not raw.isdecimal() or not 1 <= int(raw) <= MAX_LIMIT:
        return None
    return int(raw)


def _bad_limit():
    return {"error": f"Parametar limit mora biti ceo broj od 1 do {MAX_LIMIT}."}, 400


@rankings_bp.get("/authors/top")
@jwt_required()
def top_authors():
    limit = _limit()
    if limit is None:
        return _bad_limit()
    return author_ranking_service.get_top_authors_cached(limit)


@rankings_bp.get("/locations/popular")
@jwt_required()
def popular_locations():
    limit = _limit(DEFAULT_LOCATIONS_LIMIT)
    if limit is None:
        return _bad_limit()
    return popular_location_service.get_popular_locations_cached(limit)
