import logging
import math
import os
import smtplib
import ssl
from email.message import EmailMessage

from backend.infra.email.brevo_email import send_brevo_email
from backend.infra.email.redirect import delivery_address


logger = logging.getLogger(__name__)


class SMTPConfigurationError(ValueError):
    """SMTP konfiguracija nije ispravna."""


class EmailProviderConfigurationError(ValueError):
    """Izabrani provajder za slanje imejla nije podržan."""


def _read_bool(name: str, default: str) -> bool:
    value = os.getenv(name, default).strip().lower()
    if value not in ("true", "false"):
        raise SMTPConfigurationError(f"{name} mora biti true ili false.")
    return value == "true"


def send_email_worker(to: str, subject: str, body: str) -> None:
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


def _send_smtp_email(to: str, subject: str, body: str) -> None:
    host = os.getenv("SMTP_HOST", "").strip()
    sender = os.getenv("SMTP_FROM", "").strip()
    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    use_ssl = _read_bool("SMTP_USE_SSL", "false")
    use_tls = _read_bool("SMTP_USE_TLS", "true")

    if not host or not sender:
        raise SMTPConfigurationError("SMTP_HOST i SMTP_FROM moraju biti podešeni.")
    if use_ssl and use_tls:
        raise SMTPConfigurationError(
            "SMTP_USE_SSL i SMTP_USE_TLS ne mogu istovremeno biti true."
        )
    if bool(username) != bool(password):
        raise SMTPConfigurationError(
            "SMTP_USERNAME i SMTP_PASSWORD moraju biti podešeni zajedno."
        )
    if username and not (use_ssl or use_tls):
        raise SMTPConfigurationError(
            "SMTP autentifikacija zahteva TLS ili SSL."
        )

    default_port = "465" if use_ssl else "587" if use_tls else "25"
    try:
        port = int(os.getenv("SMTP_PORT", default_port))
        if not 1 <= port <= 65535:
            raise ValueError()
    except ValueError as exc:
        raise SMTPConfigurationError(
            "SMTP_PORT mora biti ceo broj između 1 i 65535."
        ) from exc

    try:
        timeout = float(os.getenv("SMTP_TIMEOUT", "10"))
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError()
    except ValueError as exc:
        raise SMTPConfigurationError(
            "SMTP_TIMEOUT mora biti pozitivan broj."
        ) from exc

    message = EmailMessage()
    message["From"] = sender
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

  
    delivery = delivery_address(to)
    envelope = {} if delivery == to else {"to_addrs": [delivery]}

    if use_ssl:
        with smtplib.SMTP_SSL(
            host,
            port,
            context=ssl.create_default_context(),
            timeout=timeout,
        ) as smtp:
            if username and password:
                smtp.login(username, password)
            smtp.send_message(message, **envelope)
    else:
        with smtplib.SMTP(host, port, timeout=timeout) as smtp:
            if use_tls:
                smtp.starttls(context=ssl.create_default_context())
            if username and password:
                smtp.login(username, password)
            smtp.send_message(message, **envelope)
