import logging
from typing import Callable

from redis import Redis
from redis.exceptions import RedisError

from backend.infra.email.jobs import save_job_status
from backend.infra.email.provider import send_email_worker


logger = logging.getLogger(__name__)


def run_email_job(
    job_id: str,
    redis_url: str,
    to: str,
    subject: str,
    body: str,
    sender: Callable[[str, str, str], None] | None = None,
    redis_factory: type[Redis] | None = None,
) -> None:
    """Izvršava email posao i beleži njegov rezultat."""
    if sender is None:
        sender = send_email_worker

    redis_factory = redis_factory or Redis
    try:
        with redis_factory.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1,
        ) as client:
            save_job_status(client, job_id, "sending")
            try:
                sender(to, subject, body)
            except Exception as exc:
                error = type(exc).__name__
                save_job_status(client, job_id, "failed", error)
                logger.error("Email posao %s nije uspeo: %s", job_id, error)
                return
            save_job_status(client, job_id, "sent")
            logger.info("Email posao uspešno završen: %s", job_id)
    except RedisError:
        logger.exception("Redis nije dostupan za email posao: %s", job_id)
