import logging
import time
from datetime import datetime, timedelta, timezone

from backend.bootstrap import create_app
from backend.bootstrap.extensions import db
from backend.infra.persistence.models.role_request_email import (
    RoleRequestEmail,
)
from backend.infra.email.provider import send_email_worker


logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 5
RETRY_BASE_SECONDS = 60
POLL_INTERVAL_SECONDS = 2


def process_next_email() -> bool:
    """Process one pending email notification."""

    try:
        notification = (
            RoleRequestEmail.query
            .filter(
                RoleRequestEmail.status == "pending",
                RoleRequestEmail.next_attempt_at
                <= datetime.now(timezone.utc),
            )
            .order_by(
                RoleRequestEmail.next_attempt_at.asc(),
                RoleRequestEmail.id.asc(),
            )
            .with_for_update(skip_locked=True)
            .first()
        )

        if notification is None:
            db.session.rollback()
            return False

        notification_id = notification.id
        notification.attempts += 1

        try:
            send_email_worker(
                to=notification.recipient,
                subject=notification.subject,
                body=notification.body,
            )

        except Exception as exc:
            notification.last_error = type(exc).__name__

            if notification.attempts >= MAX_ATTEMPTS:
                notification.status = "failed"

            else:
                delay = RETRY_BASE_SECONDS * (
                    2 ** (notification.attempts - 1)
                )

                notification.next_attempt_at = (
                    datetime.now(timezone.utc)
                    + timedelta(seconds=delay)
                )

        else:
            notification.status = "sent"
            notification.sent_at = datetime.now(timezone.utc)
            notification.last_error = None

        status = notification.status
        attempts = notification.attempts

        db.session.commit()

        logger.info(
            "Email notification %s: status=%s, attempts=%s",
            notification_id,
            status,
            attempts,
        )

        return True

    except Exception:
        db.session.rollback()
        raise


def main(stop_event=None) -> None:
    """Run the persistent email worker."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    app = create_app()

    logger.info("Role request email worker started.")

    try:
        while stop_event is None or not stop_event.is_set():
            try:
                with app.app_context():
                    processed = process_next_email()

                if processed:
                    continue

            except Exception:
                logger.exception(
                    "Email worker encountered an error."
                )

            if stop_event is None:
                time.sleep(POLL_INTERVAL_SECONDS)
            else:
                stop_event.wait(POLL_INTERVAL_SECONDS)

    except KeyboardInterrupt:
        pass

    finally:
        logger.info("Role request email worker stopped.")


if __name__ == "__main__":
    main()