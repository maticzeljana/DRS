from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from backend.api.utils import load_json
from backend.services import location_service

from .schemas import location_in, location_out, locations_out

locations_bp = Blueprint("locations", __name__, url_prefix="/locations")


def _current_user_id() -> int:
    # JWT identity je id korisnika kao string (dogovor tima)
    return int(get_jwt_identity())


@locations_bp.get("")
@jwt_required()
def list_locations():
    return locations_out.dump(location_service.list_all())


@locations_bp.get("/<int:location_id>")
@jwt_required()
def get_location(location_id: int):
    return location_out.dump(location_service.get(location_id))


@locations_bp.post("")
@jwt_required()
def create_location():
    data = load_json(location_in)
    location = location_service.create(_current_user_id(), data)
    return location_out.dump(location), 201


@locations_bp.put("/<int:location_id>")
@jwt_required()
def update_location(location_id: int):
    data = load_json(location_in)
    location = location_service.update(location_id, _current_user_id(), data)
    return location_out.dump(location)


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
    return location_out.dump(location)