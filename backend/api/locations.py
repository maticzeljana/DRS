from flask import Blueprint, g, request

from backend.infra.security.auth import login_required, role_required
from backend.services.location_service import (
    InvalidLocationData,
    LocationNotFound,
    NotLocationAuthor,
    create_location,
    delete_location,
    location_to_dict,
    set_location_image,
    update_location,
)

locations_bp = Blueprint("locations", __name__, url_prefix="/locations")


@locations_bp.post("")
@role_required("author")
def create():
    location = create_location(g.user, request.get_json(silent=True))
    return location_to_dict(location), 201


@locations_bp.put("/<int:location_id>")
@login_required
def update(location_id):
    location = update_location(location_id, g.user, request.get_json(silent=True))
    return location_to_dict(location)


@locations_bp.delete("/<int:location_id>")
@login_required
def delete(location_id):
    delete_location(location_id, g.user)
    return "", 204


@locations_bp.put("/<int:location_id>/image")
@login_required
def upload_image(location_id):
    location = set_location_image(location_id, g.user, request.files.get("image"))
    return location_to_dict(location)


@locations_bp.errorhandler(InvalidLocationData)
def handle_invalid_data(e):
    return {"error": str(e), "fields": e.errors}, 400


@locations_bp.errorhandler(LocationNotFound)
def handle_not_found(e):
    return {"error": "Lokacija ne postoji."}, 404


@locations_bp.errorhandler(NotLocationAuthor)
def handle_not_author(e):
    return {"error": "Samo autor lokacije može da je menja ili briše."}, 403