from backend.bootstrap.extensions import db


class Favorite(db.Model):
    """Omiljena lokacija korisnika. Jedan red po paru (korisnik, lokacija)."""

    __tablename__ = "favorites"

    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    location_id = db.Column(
        db.Integer,
        db.ForeignKey("locations.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )

    def __repr__(self) -> str:
        return f"<Favorite user={self.user_id} loc={self.location_id}>"