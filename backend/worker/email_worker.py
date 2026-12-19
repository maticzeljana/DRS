
import logging
import os
import smtplib
import ssl
from email.message import EmailMessage

from redis import Redis
from redis.exceptions import RedisError

from backend.infra.notifications.email_jobs import save_job_status


logger = logging.getLogger(__name__)


def send_email_worker(to: str, subject: str, body: str) -> None:
    """Šalje imejl iz zasebnog procesa koristeći SMTP konfiguraciju."""

    host = os.getenv("SMTP_HOST")
    username = os.getenv("SMTP_USERNAME")
    password = os.getenv("SMTP_PASSWORD")
    sender = os.getenv("SMTP_FROM")
    use_ssl = os.getenv("SMTP_USE_SSL", "false").lower() == "true"
    use_tls = os.getenv("SMTP_USE_TLS", "true").lower() == "true"

    if not host or not sender:
        raise ValueError(
            "SMTP_HOST i SMTP_FROM moraju biti podešeni."
        )

    port = int(os.getenv("SMTP_PORT", "587"))

    message = EmailMessage()
    message["From"] = sender
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    if use_ssl:
        with smtplib.SMTP_SSL(
            host,
            port,
            context=ssl.create_default_context(),
            timeout=10,
        ) as smtp:

            if username and password:
                smtp.login(username, password)

            smtp.send_message(message)

    else:
        with smtplib.SMTP(
            host,
            port,
            timeout=10,
        ) as smtp:

            if use_tls:
                smtp.starttls(
                    context=ssl.create_default_context()
                )

            if username and password:
                smtp.login(username, password)

            smtp.send_message(message)


def run_email_job(
    job_id: str,
    redis_url: str,
    to: str,
    subject: str,
    body: str,
) -> None:
    """Izvršava email posao i beleži njegov rezultat."""

    try:
        with Redis.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1,
        ) as client:

            save_job_status(client, job_id, "sending")

            try:
                send_email_worker(to, subject, body)

            except Exception as exc:
                save_job_status(
                    client,
                    job_id,
                    "failed",
                    type(exc).__name__,
                )

                logger.error(
                    "Email posao %s nije uspeo: %s",
                    job_id,
                    type(exc).__name__,
                )
                return

            save_job_status(client, job_id, "sent")

            logger.info(
                "Email posao uspešno završen: %s",
                job_id,
            )

    except RedisError:
        logger.exception(
            "Redis nije dostupan za email posao: %s",
            job_id,
        )