from sqlalchemy.orm import validates

from backend.bootstrap.extensions import db
from backend.domain import Difficulty


class Location(db.Model):
    __tablename__ = "locations"
    __table_args__ = (
        db.CheckConstraint("latitude BETWEEN -90 AND 90", name="ck_locations_latitude"),
        db.CheckConstraint("longitude BETWEEN -180 AND 180", name="ck_locations_longitude"),
    )

    id = db.Column(db.Integer, primary_key=True)
    author_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(150), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    water_type = db.Column(db.String(30), nullable=False)
    target_fish = db.Column(db.JSON, nullable=False, default=list)
    season = db.Column(db.String(50), nullable=False)
    time_of_day = db.Column(db.String(50), nullable=False)
    duration = db.Column(db.String(50), nullable=False)
    difficulty = db.Column(db.String(20), nullable=False)
    anglers_count = db.Column(db.Integer, nullable=False)
    equipment = db.Column(db.Text, nullable=False)
    technique = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(500), nullable=True)
    tags = db.Column(db.JSON, nullable=False, default=list)

     # Autor lokacije (za prikaz imena). Ne menja bazu, pa ne treba migracija.
    author = db.relationship("User", lazy="joined")

    @validates("difficulty")
    def _validate_difficulty(self, _key, value):
        return Difficulty(value).value

    def __repr__(self) -> str:
        return f"<Location {self.id} {self.name}>"