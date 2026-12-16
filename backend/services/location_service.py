
from backend.bootstrap.extensions import db
from backend.domain import NotFoundError, PermissionDeniedError, UserRole
from backend.infra.media import save_image
from backend.infra.persistence.models import Location, User


def list_all() -> list[Location]:
    return Location.query.order_by(Location.id.desc()).all()


def get(location_id: int) -> Location:
    location = db.session.get(Location, location_id)
    if location is None:
        raise NotFoundError("Lokacija ne postoji.")
    return location


def _get_own(location_id: int, user_id: int) -> Location:
    # Prvo se proverava da lokacija postoji, pa da li je korisnik njen autor.
    location = get(location_id)
    if location.author_id != user_id:
        raise PermissionDeniedError("Samo autor lokacije može da je menja ili briše.")
    return location


def create(author_id: int, data: dict) -> Location:
    author = db.session.get(User, author_id)
    if author is None or not author.has_role(UserRole.AUTHOR):
        raise PermissionDeniedError("Samo autori mogu da dodaju lokacije.")
    location = Location(author_id=author_id, **data)
    db.session.add(location)
    db.session.commit()
    return location


def update(location_id: int, user_id: int, data: dict) -> Location:
    location = _get_own(location_id, user_id)
    for key, value in data.items():
        setattr(location, key, value)
    db.session.commit()
    return location


def delete(location_id: int, user_id: int) -> None:
    location = _get_own(location_id, user_id)
    db.session.delete(location)
    db.session.commit()


def set_image(location_id: int, user_id: int, file) -> Location:
    location = _get_own(location_id, user_id)  # slika se šalje tek kad je vlasništvo potvrđeno
    location.image_url = save_image(file, "locations")
    db.session.commit()
    return location