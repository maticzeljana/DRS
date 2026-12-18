
import logging
import os
import smtplib
import ssl
from email.message import EmailMessage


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
        logger.error("SMTP_HOST i SMTP_FROM moraju biti podešeni.")
        return

    message = EmailMessage()
    message["From"] = sender
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    try:
        port = int(os.getenv("SMTP_PORT", "587"))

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
            with smtplib.SMTP(host, port, timeout=10) as smtp:
                if use_tls:
                    smtp.starttls(context=ssl.create_default_context())

                if username and password:
                    smtp.login(username, password)

                smtp.send_message(message)

        logger.info("Imejl uspešno poslat na %s", to)

    except Exception:
        logger.exception("Greška prilikom slanja imejla na %s", to)
