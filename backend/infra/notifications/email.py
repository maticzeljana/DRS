
import logging
from multiprocessing import get_context

from backend.worker.email_worker import send_email_worker


logger = logging.getLogger(__name__)


def send_email(to: str, subject: str, body: str) -> None:
    """Pokreće zaseban proces za slanje imejla."""

    context = get_context("spawn")
    
    process = context.Process(
        target=send_email_worker,
        args=(to, subject, body),
        name="email-worker",
    )

    process.daemon = False
    process.start()

    logger.info("Pokrenut proces za slanje imejla na %s", to)
