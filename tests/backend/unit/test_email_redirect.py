
from unittest.mock import MagicMock, patch

import pytest

from backend.infra.email.brevo_email import send_brevo_email
from backend.infra.email.redirect import delivery_address
from backend.infra.email.provider import send_email_worker

INBOX = "demo.inbox@gmail.com"


@pytest.fixture(autouse=True)
def config(monkeypatch):
    for name, value in {
        "EMAIL_REDIRECT_TO": INBOX,
        "EMAIL_PROVIDER": "smtp",
        "SMTP_HOST": "localhost",
        "SMTP_FROM": "app@example.com",
        "SMTP_USERNAME": "",
        "SMTP_PASSWORD": "",
        "SMTP_USE_TLS": "false",
        "SMTP_USE_SSL": "false",
        "BREVO_API_KEY": "key",
        "BREVO_SENDER_EMAIL": "app@example.com",
    }.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("EMAIL_REDIRECT_DOMAIN", raising=False)


def test_only_test_addresses_are_redirected():
    assert delivery_address("Author@Fishing.local") == INBOX
    assert delivery_address("osoba@gmail.com") == "osoba@gmail.com"


def test_disabled_when_inbox_is_empty(monkeypatch):
    monkeypatch.setenv("EMAIL_REDIRECT_TO", "")

    assert delivery_address("author@fishing.local") == "author@fishing.local"


def test_smtp_keeps_original_to_header():
    with patch("backend.infra.email.provider.smtplib.SMTP") as smtp_class:
        send_email_worker("author@fishing.local", "Naslov", "Tekst")

    send = smtp_class.return_value.__enter__.return_value.send_message
    assert send.call_args.args[0]["To"] == "author@fishing.local"
    assert send.call_args.kwargs == {"to_addrs": [INBOX]}


def test_brevo_sends_to_inbox_and_names_original_address():
    with patch("backend.infra.email.brevo_email.requests.post") as post:
        post.return_value = MagicMock(status_code=201)
        send_brevo_email("author@fishing.local", "Naslov", "Tekst")

    payload = post.call_args.kwargs["json"]
    assert payload["to"] == [{"email": INBOX}]
    assert payload["subject"] == "[za: author@fishing.local] Naslov"
