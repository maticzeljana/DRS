from backend.bootstrap.extensions import db


class Rating(db.Model):
    """Ocena lokacije (1–5). Jedan korisnik ima najviše jednu ocenu po lokaciji."""

    __tablename__ = "ratings"
    __table_args__ = (db.CheckConstraint("value BETWEEN 1 AND 5", name="ck_ratings_value"),)

    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    location_id = db.Column(
        db.Integer,
        db.ForeignKey("locations.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )
    value = db.Column(db.Integer, nullable=False)

    def __repr__(self) -> str:
        return f"<Rating user={self.user_id} loc={self.location_id} {self.value}>"