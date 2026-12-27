
import logging
import os
import smtplib
import ssl
import math
from email.message import EmailMessage

from redis import Redis
from redis.exceptions import RedisError

from backend.infra.notifications.email_jobs import save_job_status
from backend.infra.email.brevo_email import send_brevo_email



logger = logging.getLogger(__name__)
class SMTPConfigurationError(ValueError):
    """SMTP konfiguracija nije ispravna."""

class EmailProviderConfigurationError(ValueError):
    """Izabrani provajder za slanje imejla nije podržan."""


def _read_bool(name: str, default: str) -> bool:
    """Čita i validira logičku vrednost iz konfiguracije."""

    value = os.getenv(name, default).strip().lower()

    if value not in ("true", "false"):
        raise SMTPConfigurationError(
            f"{name} mora biti true ili false."
        )

    return value == "true"

def send_email_worker(
    to: str,
    subject: str,
    body: str,
) -> None:
    """Šalje imejl preko konfigurisanog provajdera."""

    provider = os.getenv("EMAIL_PROVIDER", "smtp").strip().lower()

    if provider == "smtp":
        _send_smtp_email(to, subject, body)
        return

    if provider == "brevo":
        send_brevo_email(to, subject, body)
        return

    raise EmailProviderConfigurationError(
        "EMAIL_PROVIDER mora biti 'smtp' ili 'brevo'."
    )


def _send_smtp_email(
    to: str,
    subject: str,
    body: str,
) -> None:
    """Validira SMTP konfiguraciju i šalje imejl."""

    host = os.getenv("SMTP_HOST", "").strip()
    sender = os.getenv("SMTP_FROM", "").strip()
    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")

    use_ssl = _read_bool("SMTP_USE_SSL", "false")
    use_tls = _read_bool("SMTP_USE_TLS", "true")

    # Validacija obaveznih parametara.
    if not host or not sender:
        raise SMTPConfigurationError(
            "SMTP_HOST i SMTP_FROM moraju biti podešeni."
        )

    # SSL i STARTTLS ne mogu biti istovremeno uključeni.
    if use_ssl and use_tls:
        raise SMTPConfigurationError(
            "SMTP_USE_SSL i SMTP_USE_TLS "
            "ne mogu istovremeno biti true."
        )

    # Korisničko ime i lozinka moraju biti podešeni zajedno.
    if bool(username) != bool(password):
        raise SMTPConfigurationError(
            "SMTP_USERNAME i SMTP_PASSWORD "
            "moraju biti podešeni zajedno."
        )

    # Ne šaljemo kredencijale preko nešifrovane konekcije.
    if username and not (use_ssl or use_tls):
        raise SMTPConfigurationError(
            "SMTP autentifikacija zahteva TLS ili SSL."
        )

    # Podrazumevani port zavisi od režima konekcije.
    default_port = (
        "465" if use_ssl else "587" if use_tls else "25"
    )

    try:
        port = int(os.getenv("SMTP_PORT", default_port))

        if not 1 <= port <= 65535:
            raise ValueError()

    except ValueError as exc:
        raise SMTPConfigurationError(
            "SMTP_PORT mora biti ceo broj između 1 i 65535."
        ) from exc

    # Validacija mrežnog timeout-a.
    try:
        timeout = float(os.getenv("SMTP_TIMEOUT", "10"))

        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError()

    except ValueError as exc:
        raise SMTPConfigurationError(
            "SMTP_TIMEOUT mora biti pozitivan broj."
        ) from exc

    # Kreiranje poruke.
    message = EmailMessage()
    message["From"] = sender
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    # Slanje preko implicitnog TLS-a (SMTP_SSL).
    if use_ssl:
        with smtplib.SMTP_SSL(
            host,
            port,
            context=ssl.create_default_context(),
            timeout=timeout,
        ) as smtp:

            if username and password:
                smtp.login(username, password)

            smtp.send_message(message)

    # Slanje preko SMTP-a sa opcionim STARTTLS-om.
    else:
        with smtplib.SMTP(
            host,
            port,
            timeout=timeout,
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
                error = type(exc).__name__

                if isinstance(exc, SMTPConfigurationError):
                    error = f"{error}: {exc}"

                save_job_status(
                    client,
                    job_id,
                    "failed",
                    error,
                )

                logger.error(
                    "Email posao %s nije uspeo: %s",
                    job_id,
                    error,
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