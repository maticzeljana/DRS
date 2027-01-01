import os

import requests

from .redirect import delivery_address


BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"
BREVO_TIMEOUT_SECONDS = 10


class BrevoEmailError(RuntimeError):
    """Raised when Brevo cannot accept an email."""


def send_brevo_email(
    to: str,
    subject: str,
    body: str,
) -> None:
    """Send a transactional email through the Brevo HTTP API."""

    api_key = os.getenv("BREVO_API_KEY", "").strip()
    sender_email = os.getenv("BREVO_SENDER_EMAIL", "").strip()
    sender_name = os.getenv("BREVO_SENDER_NAME", "DRS Fishing").strip()

    if not api_key or not sender_email:
        raise BrevoEmailError(
            "BREVO_API_KEY i BREVO_SENDER_EMAIL moraju biti podešeni."
        )


    delivery = delivery_address(to)
    if delivery != to:
        subject = f"[za: {to}] {subject}"

    payload = {
        "sender": {
            "name": sender_name or "DRS Fishing",
            "email": sender_email,
        },
        "to": [
            {
                "email": delivery,
            }
        ],
        "subject": subject,
        "textContent": body,
    }

    headers = {
        "accept": "application/json",
        "api-key": api_key,
        "content-type": "application/json",
    }

    try:
        response = requests.post(
            BREVO_API_URL,
            json=payload,
            headers=headers,
            timeout=BREVO_TIMEOUT_SECONDS,
            allow_redirects=False,
        )
    except requests.Timeout:
        raise BrevoEmailError(
            "Isteklo je vreme čekanja na Brevo API."
        ) from None
    except requests.RequestException:
        raise BrevoEmailError(
            "Neuspešna komunikacija sa Brevo API-jem."
        ) from None

    if response.status_code != 201:
        raise BrevoEmailError(
            f"Brevo API je vratio HTTP status {response.status_code}."
        )