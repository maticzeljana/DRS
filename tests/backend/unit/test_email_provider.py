import smtplib
from unittest.mock import patch

import pytest

from backend.infra.email.brevo_email import BrevoEmailError
from backend.infra.email.provider import (
    EmailProviderConfigurationError,
    send_email_worker,
)


@pytest.fixture
def providers():
    with (
        patch(
            "backend.infra.email.provider._send_smtp_email"
        ) as smtp,
        patch(
            "backend.infra.email.provider.send_brevo_email"
        ) as brevo,
    ):
        yield smtp, brevo


@pytest.mark.parametrize(
    "provider",
    ["smtp", "SMTP", "Smtp", "  smtp  "],
)
def test_selects_smtp_provider(monkeypatch, providers, provider):
    smtp, brevo = providers

    monkeypatch.setenv("EMAIL_PROVIDER", provider)

    send_email_worker("user@example.com", "Test", "Body")

    smtp.assert_called_once_with(
        "user@example.com",
        "Test",
        "Body",
    )
    brevo.assert_not_called()


@pytest.mark.parametrize(
    "provider",
    ["brevo", "BREVO", "Brevo", "  brevo  "],
)
def test_selects_brevo_provider(monkeypatch, providers, provider):
    smtp, brevo = providers

    monkeypatch.setenv("EMAIL_PROVIDER", provider)

    send_email_worker("user@example.com", "Test", "Body")

    brevo.assert_called_once_with(
        "user@example.com",
        "Test",
        "Body",
    )
    smtp.assert_not_called()


def test_defaults_to_smtp_when_provider_missing(
    monkeypatch,
    providers,
):
    smtp, brevo = providers

    monkeypatch.delenv("EMAIL_PROVIDER", raising=False)

    send_email_worker("user@example.com", "Test", "Body")

    smtp.assert_called_once_with(
        "user@example.com",
        "Test",
        "Body",
    )
    brevo.assert_not_called()


@pytest.mark.parametrize(
    "provider",
    ["invalid", "gmail", "http", "", "   "],
)
def test_rejects_invalid_provider(
    monkeypatch,
    providers,
    provider,
):
    smtp, brevo = providers

    monkeypatch.setenv("EMAIL_PROVIDER", provider)

    with pytest.raises(
        EmailProviderConfigurationError,
        match="EMAIL_PROVIDER",
    ):
        send_email_worker("user@example.com", "Test", "Body")

    smtp.assert_not_called()
    brevo.assert_not_called()


def test_brevo_error_propagates_without_smtp_fallback(
    monkeypatch,
    providers,
):
    smtp, brevo = providers

    monkeypatch.setenv("EMAIL_PROVIDER", "brevo")

    brevo.side_effect = BrevoEmailError("Brevo unavailable")

    with pytest.raises(BrevoEmailError, match="Brevo unavailable"):
        send_email_worker("user@example.com", "Test", "Body")

    brevo.assert_called_once()
    smtp.assert_not_called()


def test_smtp_error_propagates_without_brevo_fallback(
    monkeypatch,
    providers,
):
    smtp, brevo = providers

    monkeypatch.setenv("EMAIL_PROVIDER", "smtp")

    smtp.side_effect = smtplib.SMTPException("SMTP unavailable")

    with pytest.raises(smtplib.SMTPException, match="SMTP unavailable"):
        send_email_worker("user@example.com", "Test", "Body")

    smtp.assert_called_once()
    brevo.assert_not_called()


def test_provider_can_change_between_calls(
    monkeypatch,
    providers,
):
    smtp, brevo = providers

    monkeypatch.setenv("EMAIL_PROVIDER", "smtp")
    send_email_worker("first@example.com", "First", "Body")

    monkeypatch.setenv("EMAIL_PROVIDER", "brevo")
    send_email_worker("second@example.com", "Second", "Body")

    smtp.assert_called_once_with(
        "first@example.com",
        "First",
        "Body",
    )

    brevo.assert_called_once_with(
        "second@example.com",
        "Second",
        "Body",
    )