from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from backend.api.utils import load_json
from backend.services import follow_service, location_service, rating_service

from .schemas import location_in, location_out, locations_out, rating_in

locations_bp = Blueprint("locations", __name__, url_prefix="/locations")
favorites_bp = Blueprint("favorites", __name__, url_prefix="/favorites")


def _current_user_id() -> int:
    # JWT identity je id korisnika kao string (dogovor tima)
    return int(get_jwt_identity())


def _location_json(location):
    """Lokacija sa prosečnom ocenom, brojem omiljenih i podacima o trenutnom korisniku."""
    location_service.attach_stats([location], _current_user_id())
    return location_out.dump(location)


@locations_bp.get("")
@jwt_required()
def list_locations():
    items = location_service.list_all()
    location_service.attach_stats(items, _current_user_id())
    return locations_out.dump(items)


@locations_bp.get("/<int:location_id>")
@jwt_required()
def get_location(location_id: int):
    return _location_json(location_service.get(location_id))


@locations_bp.post("")
@jwt_required()
def create_location():
    data = load_json(location_in)
    location = location_service.create(_current_user_id(), data)
    return _location_json(location), 201


@locations_bp.put("/<int:location_id>")
@jwt_required()
def update_location(location_id: int):
    # PUT menja celu lokaciju, pa su sva polja obavezna (isto kao pri dodavanju)
    data = load_json(location_in)
    location = location_service.update(location_id, _current_user_id(), data)
    return _location_json(location)


@locations_bp.delete("/<int:location_id>")
@jwt_required()
def delete_location(location_id: int):
    location_service.delete(location_id, _current_user_id())
    return "", 204


@locations_bp.put("/<int:location_id>/image")
@jwt_required()
def upload_location_image(location_id: int):
    location = location_service.set_image(
        location_id, _current_user_id(), request.files.get("image")
    )
    return _location_json(location)


@locations_bp.put("/<int:location_id>/rating")
@jwt_required()
def rate_location(location_id: int):
    data = load_json(rating_in)
    rating_service.set_rating(location_id, _current_user_id(), data["value"])
    return _location_json(location_service.get(location_id))


@locations_bp.delete("/<int:location_id>/rating")
@jwt_required()
def remove_rating(location_id: int):
    rating_service.remove_rating(location_id, _current_user_id())
    return _location_json(location_service.get(location_id))


@locations_bp.put("/<int:location_id>/favorite")
@jwt_required()
def add_favorite(location_id: int):
    rating_service.add_favorite(location_id, _current_user_id())
    return _location_json(location_service.get(location_id))


@locations_bp.delete("/<int:location_id>/favorite")
@jwt_required()
def remove_favorite(location_id: int):
    rating_service.remove_favorite(location_id, _current_user_id())
    return _location_json(location_service.get(location_id))


@favorites_bp.get("")
@jwt_required()
def list_favorites():
    return locations_out.dump(location_service.list_favorites(_current_user_id()))

@locations_bp.put("/<int:location_id>/follow")
@jwt_required()
def follow_location(location_id: int):
    """Omogućava prijavljenom korisniku da prati lokaciju."""

    follow_service.follow_location(
        location_id,
        _current_user_id(),
    )

    return {"following": True}, 200


@locations_bp.delete("/<int:location_id>/follow")
@jwt_required()
def unfollow_location(location_id: int):
    """Prekida praćenje lokacije."""

    follow_service.unfollow_location(
        location_id,
        _current_user_id(),
    )

    return {"following": False}, 200


@locations_bp.get("/<int:location_id>/follow")
@jwt_required()
def get_follow_status(location_id: int):
    """Vraća trenutno stanje praćenja lokacije."""

    following = follow_service.is_following(
        location_id,
        _current_user_id(),
    )

    return {"following": following}, 200