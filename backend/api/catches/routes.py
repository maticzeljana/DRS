from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from backend.infra.media import save_image
from backend.services import catch_service
from backend.services.catch_service import CatchNotFound, LocationNotFound, NotCatchOwner

from .schemas import catch_in, catch_out, catches_out

catches_bp = Blueprint("catches", __name__)


def _read_request() -> tuple[dict, object]:
    """Prihvata JSON ili multipart/form-data (kada se šalje i slika u polju 'image')."""
    if request.mimetype == "multipart/form-data":
        return request.form.to_dict(), request.files.get("image")
    return request.get_json(silent=True) or {}, None


def _current_user_id() -> int:
    # JWT identity je id korisnika kao string (dogovor tima)
    return int(get_jwt_identity())


# Greške validacije (marshmallow ValidationError) obrađuje zajednički handler u
# backend/api/errors.py: {"error": "Neispravni podaci.", "details": {...}}, 400.


@catches_bp.errorhandler(CatchNotFound)
def _not_found(_e):
    return {"error": "Ulov ne postoji."}, 404


@catches_bp.errorhandler(LocationNotFound)
def _location_not_found(_e):
    return {"error": "Lokacija ne postoji."}, 404


@catches_bp.errorhandler(NotCatchOwner)
def _forbidden(_e):
    return {"error": "Možeš da menjaš samo svoje zapise."}, 403


# --- ulovi na lokaciji ---

@catches_bp.get("/locations/<int:location_id>/catches")
@jwt_required()
def list_location_catches(location_id: int):
    catch_service.ensure_location_exists(location_id)  # 404 za nepostojeću lokaciju
    catches = catch_service.list_for_location(location_id)
    record = catch_service.record_for_location(location_id)
    return {
        "items": catches_out.dump(catches),
        "record": catch_out.dump(record) if record else None,
    }


@catches_bp.post("/locations/<int:location_id>/catches")
@jwt_required()
def create_catch(location_id: int):
    raw, image = _read_request()
    data = catch_in.load(raw)
    # Sve provere PRE slanja slike: podaci (šema), pa lokacija.
    # Tako neuspeo zahtev ne ostavlja sliku na Cloudinary-ju bez zapisa u bazi.
    catch_service.ensure_location_exists(location_id)
    image_url = save_image(image, folder="catches") if image else None
    catch = catch_service.create(_current_user_id(), location_id, data, image_url)
    return catch_out.dump(catch), 201


# --- moji ulovi ---

@catches_bp.get("/catches/mine")
@jwt_required()
def my_catches():
    return catches_out.dump(catch_service.list_for_user(_current_user_id()))


@catches_bp.get("/catches/<int:catch_id>")
@jwt_required()
def get_catch(catch_id: int):
    return catch_out.dump(catch_service.get_own(catch_id, _current_user_id()))


@catches_bp.put("/catches/<int:catch_id>")
@jwt_required()
def update_catch(catch_id: int):
    # PUT menja ceo zapis, pa su sva polja obavezna (isto kao pri unosu)
    raw, image = _read_request()
    data = catch_in.load(raw)
    catch_service.get_own(catch_id, _current_user_id())  # prvo provera vlasništva, pa tek onda slanje slike
    if image:
        data["image_url"] = save_image(image, folder="catches")
    catch = catch_service.update(catch_id, _current_user_id(), data)
    return catch_out.dump(catch)


@catches_bp.delete("/catches/<int:catch_id>")
@jwt_required()
def delete_catch(catch_id: int):
    catch_service.delete(catch_id, _current_user_id())
    return "", 204
