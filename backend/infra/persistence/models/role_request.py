from datetime import datetime, timezone

from sqlalchemy.orm import validates

from backend.bootstrap.extensions import db
from backend.domain.role_request_status import RoleRequestStatus


class RoleRequest(db.Model):
    __tablename__ = "role_requests"
    
    __table_args__ = (
        db.Index(
            "uq_role_requests_pending_user_id",
            "user_id",
            unique=True,
            postgresql_where=db.text("status = 'pending'"),
            sqlite_where=db.text("status = 'pending'"),
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default=RoleRequestStatus.PENDING.value,
    )

    reject_reason = db.Column(db.Text, nullable=True)

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    @validates("status")
    def _validate_status(self, _key, value):
        return RoleRequestStatus(value).value

    def __repr__(self) -> str:
        return f"<RoleRequest {self.id} user={self.user_id} status={self.status}>"