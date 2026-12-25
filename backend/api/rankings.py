
from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from backend.services import author_ranking_service

DEFAULT_LIMIT = 5
MAX_LIMIT = 50

rankings_bp = Blueprint("rankings", __name__)


def _limit() -> int | None:
    """Parametar ?limit=, ili None ako nije ceo broj od 1 do MAX_LIMIT."""
    raw = request.args.get("limit", str(DEFAULT_LIMIT))
    if not raw.isdecimal() or not 1 <= int(raw) <= MAX_LIMIT:
        return None
    return int(raw)


@rankings_bp.get("/authors/top")
@jwt_required()
def top_authors():
    limit = _limit()
    if limit is None:
        return {"error": f"Parametar limit mora biti ceo broj od 1 do {MAX_LIMIT}."}, 400
    return author_ranking_service.get_top_authors_cached(limit)
