import logging
from multiprocessing import get_context
from uuid import uuid4

from flask import current_app

from backend.infra.email.jobs import read_job_status, save_job_status
from backend.infra.email.process import run_email_job
from backend.infra.redis import RedisError, get_redis


logger = logging.getLogger(__name__)


class EmailSubmissionError(Exception):
    """Slanje imejla nije moglo biti pokrenuto."""


def send_email(
    to: str,
    subject: str,
    body: str,
    context_factory=None,
) -> str:
    job_id = uuid4().hex
    redis_url = current_app.config.get("REDIS_URL")
    if not redis_url:
        raise EmailSubmissionError("REDIS_URL nije konfigurisan.")

    try:
        client = get_redis()
        save_job_status(client, job_id, "pending")
    except (RedisError, ValueError) as exc:
        raise EmailSubmissionError(
            f"Nije moguće registrovati email posao {job_id}."
        ) from exc

    try:
        context = (context_factory or get_context)("spawn")
        process = context.Process(
            target=run_email_job,
            args=(job_id, redis_url, to, subject, body),
            name=f"email-worker-{job_id}",
        )
        process.daemon = False
        process.start()
    except Exception as exc:
        try:
            save_job_status(client, job_id, "failed", type(exc).__name__)
        except RedisError:
            logger.exception("Status email posla nije sačuvan: %s", job_id)
        raise EmailSubmissionError(
            f"Nije moguće pokrenuti email posao {job_id}."
        ) from exc

    logger.info("Pokrenut email posao: %s", job_id)
    return job_id


def get_email_job_status(job_id: str) -> dict | None:
    return read_job_status(get_redis(), job_id)
