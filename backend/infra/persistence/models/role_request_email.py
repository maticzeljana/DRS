from datetime import datetime, timezone

from backend.bootstrap.extensions import db


class RoleRequestEmail(db.Model):
    __tablename__ = "role_request_emails"

    __table_args__ = (
        db.CheckConstraint(
            "status IN ('pending', 'sent', 'failed')",
            name="ck_role_request_emails_status",
        ),
        db.CheckConstraint(
            "attempts >= 0",
            name="ck_role_request_emails_attempts",
        ),
        db.Index(
            "ix_role_request_emails_status_next_attempt",
            "status",
            "next_attempt_at",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    role_request_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "role_requests.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        unique=True,
    )

    recipient = db.Column(
        db.String(120),
        nullable=False,
    )

    subject = db.Column(
        db.String(255),
        nullable=False,
    )

    body = db.Column(
        db.Text,
        nullable=False,
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="pending",
    )

    attempts = db.Column(
        db.Integer,
        nullable=False,
        default=0,
    )

    last_error = db.Column(
        db.Text,
        nullable=True,
    )

    next_attempt_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    sent_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True,
    )

    def __repr__(self) -> str:
        return (
            f"<RoleRequestEmail {self.id} "
            f"request={self.role_request_id} "
            f"status={self.status}>"
        )