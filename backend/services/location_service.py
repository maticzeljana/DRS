from backend.bootstrap.extensions import db
from backend.domain import Difficulty
from backend.infra.media import save_image
from backend.infra.persistence.models import Location

ALLOWED_TAGS = {"noćni ribolov", "besplatno", "pogodno za decu", "potrebna dozvola"}


TEXT_FIELDS = {
    "name": 150,
    "water_type": 30,
    "season": 50,
    "time_of_day": 50,
    "duration": 50,
    "equipment": None,
    "technique": None,
}


class InvalidLocationData(Exception):
    def __init__(self, errors: dict):
        super().__init__("Neispravni podaci.")
        self.errors = errors


class LocationNotFound(Exception):
    pass


class NotLocationAuthor(Exception):
    pass


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_location_data(data) -> dict:
    """Proverava podatke iz zahteva. Vraća očišćene podatke ili baca InvalidLocationData."""
    if not isinstance(data, dict):
        raise InvalidLocationData({"body": "Telo zahteva mora biti JSON objekat."})

    errors = {}
    cleaned = {}

    for field, max_length in TEXT_FIELDS.items():
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            errors[field] = "Obavezno polje."
        elif max_length and len(value.strip()) > max_length:
            errors[field] = f"Najviše {max_length} karaktera."
        else:
            cleaned[field] = value.strip()

    latitude = data.get("latitude")
    if not _is_number(latitude):
        errors["latitude"] = "Mora biti broj."
    elif not -90 <= latitude <= 90:
        errors["latitude"] = "Geografska širina mora biti između -90 i 90."
    else:
        cleaned["latitude"] = float(latitude)

    longitude = data.get("longitude")
    if not _is_number(longitude):
        errors["longitude"] = "Mora biti broj."
    elif not -180 <= longitude <= 180:
        errors["longitude"] = "Geografska dužina mora biti između -180 i 180."
    else:
        cleaned["longitude"] = float(longitude)

    difficulty = data.get("difficulty")
    if difficulty not in {d.value for d in Difficulty}:
        errors["difficulty"] = "Dozvoljeno: beginner, intermediate, advanced."
    else:
        cleaned["difficulty"] = difficulty

    anglers_count = data.get("anglers_count")
    if not isinstance(anglers_count, int) or isinstance(anglers_count, bool) or anglers_count < 1:
        errors["anglers_count"] = "Mora biti ceo broj, najmanje 1."
    else:
        cleaned["anglers_count"] = anglers_count

    target_fish = data.get("target_fish")
    if (
        not isinstance(target_fish, list)
        or not target_fish
        or not all(isinstance(f, str) and f.strip() for f in target_fish)
    ):
        errors["target_fish"] = "Navedi bar jednu vrstu ribe (lista tekstova)."
    else:
        cleaned["target_fish"] = [f.strip() for f in target_fish]

    tags = data.get("tags", [])
    if not isinstance(tags, list) or not all(t in ALLOWED_TAGS for t in tags):
        errors["tags"] = "Dozvoljene oznake: " + ", ".join(sorted(ALLOWED_TAGS)) + "."
    else:
        cleaned["tags"] = tags

    if errors:
        raise InvalidLocationData(errors)
    return cleaned


def _get_owned_location(location_id: int, user) -> Location:
    location = db.session.get(Location, location_id)
    if location is None:
        raise LocationNotFound()
    if location.author_id != user.id:
        raise NotLocationAuthor()
    return location


def create_location(author, data) -> Location:
    cleaned = validate_location_data(data)
    location = Location(author_id=author.id, **cleaned)
    db.session.add(location)
    db.session.commit()
    return location


def update_location(location_id: int, user, data) -> Location:
    location = _get_owned_location(location_id, user)  # prvo vlasništvo, pa podaci
    cleaned = validate_location_data(data)
    for field, value in cleaned.items():
        setattr(location, field, value)
    db.session.commit()
    return location


def delete_location(location_id: int, user) -> None:
    location = _get_owned_location(location_id, user)
    db.session.delete(location)
    db.session.commit()


def set_location_image(location_id: int, user, file) -> Location:
    location = _get_owned_location(location_id, user)
    location.image_url = save_image(file, "locations")
    db.session.commit()
    return location


def location_to_dict(location: Location) -> dict:
    return {
        "id": location.id,
        "author_id": location.author_id,
        "name": location.name,
        "latitude": location.latitude,
        "longitude": location.longitude,
        "water_type": location.water_type,
        "target_fish": location.target_fish,
        "season": location.season,
        "time_of_day": location.time_of_day,
        "duration": location.duration,
        "difficulty": location.difficulty,
        "anglers_count": location.anglers_count,
        "equipment": location.equipment,
        "technique": location.technique,
        "image_url": location.image_url,
        "tags": location.tags,
    }