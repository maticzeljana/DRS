from unittest.mock import MagicMock, patch

import pytest
import requests

from backend.infra.email.brevo_email import (
    BREVO_API_URL,
    BREVO_TIMEOUT_SECONDS,
    BrevoEmailError,
    send_brevo_email,
)


@pytest.fixture
def brevo_env(monkeypatch):
    monkeypatch.setenv("BREVO_API_KEY", "test-api-key")
    monkeypatch.setenv("BREVO_SENDER_EMAIL", "sender@example.com")
    monkeypatch.setenv("BREVO_SENDER_NAME", "DRS Fishing")


@pytest.fixture
def mock_post():
    with patch(
        "backend.infra.email.brevo_email.requests.post"
    ) as mocked:
        mocked.return_value = MagicMock(status_code=201)
        yield mocked


def test_brevo_sends_email_successfully(brevo_env, mock_post):
    result = send_brevo_email(
        "user@example.com",
        "Test subject",
        "Test body",
    )

    assert result is None

    mock_post.assert_called_once_with(
        BREVO_API_URL,
        json={
            "sender": {
                "name": "DRS Fishing",
                "email": "sender@example.com",
            },
            "to": [{"email": "user@example.com"}],
            "subject": "Test subject",
            "textContent": "Test body",
        },
        headers={
            "accept": "application/json",
            "api-key": "test-api-key",
            "content-type": "application/json",
        },
        timeout=BREVO_TIMEOUT_SECONDS,
        allow_redirects=False,
    )


@pytest.mark.parametrize(
    "variable",
    [
        "BREVO_API_KEY",
        "BREVO_SENDER_EMAIL",
    ],
)
@pytest.mark.parametrize("value", [None, "", "   "])
def test_brevo_rejects_missing_configuration(
    brevo_env,
    mock_post,
    monkeypatch,
    variable,
    value,
):
    if value is None:
        monkeypatch.delenv(variable, raising=False)
    else:
        monkeypatch.setenv(variable, value)

    with pytest.raises(BrevoEmailError, match="BREVO_API_KEY"):
        send_brevo_email(
            "user@example.com",
            "Test",
            "Body",
        )

    mock_post.assert_not_called()


@pytest.mark.parametrize("value", [None, "", "   "])
def test_brevo_uses_default_sender_name(
    brevo_env,
    mock_post,
    monkeypatch,
    value,
):
    if value is None:
        monkeypatch.delenv("BREVO_SENDER_NAME", raising=False)
    else:
        monkeypatch.setenv("BREVO_SENDER_NAME", value)

    send_brevo_email("user@example.com", "Test", "Body")

    payload = mock_post.call_args.kwargs["json"]

    assert payload["sender"]["name"] == "DRS Fishing"


def test_brevo_strips_configuration_whitespace(
    brevo_env,
    mock_post,
    monkeypatch,
):
    monkeypatch.setenv("BREVO_API_KEY", "  test-api-key  ")
    monkeypatch.setenv("BREVO_SENDER_EMAIL", "  sender@example.com  ")
    monkeypatch.setenv("BREVO_SENDER_NAME", "  DRS Fishing  ")

    send_brevo_email("user@example.com", "Test", "Body")

    kwargs = mock_post.call_args.kwargs

    assert kwargs["headers"]["api-key"] == "test-api-key"
    assert kwargs["json"]["sender"]["email"] == "sender@example.com"
    assert kwargs["json"]["sender"]["name"] == "DRS Fishing"


@pytest.mark.parametrize(
    "status_code",
    [200, 301, 400, 401, 403, 429, 500, 502, 503],
)
def test_brevo_rejects_unsuccessful_response(
    brevo_env,
    mock_post,
    status_code,
):
    mock_post.return_value.status_code = status_code

    with pytest.raises(
        BrevoEmailError,
        match=f"HTTP status {status_code}",
    ):
        send_brevo_email("user@example.com", "Test", "Body")

    mock_post.assert_called_once()


def test_brevo_handles_timeout(brevo_env, mock_post):
    mock_post.side_effect = requests.Timeout("Request timed out")

    with pytest.raises(BrevoEmailError, match="Isteklo"):
        send_brevo_email("user@example.com", "Test", "Body")

    mock_post.assert_called_once()


@pytest.mark.parametrize(
    "exception",
    [
        requests.ConnectionError("Connection failed"),
        requests.RequestException("Request failed"),
    ],
)
def test_brevo_handles_network_errors(
    brevo_env,
    mock_post,
    exception,
):
    mock_post.side_effect = exception

    with pytest.raises(
        BrevoEmailError,
        match="Neuspešna komunikacija",
    ):
        send_brevo_email("user@example.com", "Test", "Body")


def test_brevo_does_not_expose_api_key_in_error(
    brevo_env,
    mock_post,
):
    mock_post.side_effect = requests.RequestException(
        "Secret: test-api-key"
    )

    with pytest.raises(BrevoEmailError) as exc_info:
        send_brevo_email("user@example.com", "Test", "Body")

    assert "test-api-key" not in str(exc_info.value)


def test_brevo_does_not_expose_response_body(
    brevo_env,
    mock_post,
):
    mock_post.return_value.status_code = 401
    mock_post.return_value.text = "Sensitive response information"

    with pytest.raises(BrevoEmailError) as exc_info:
        send_brevo_email("user@example.com", "Test", "Body")

    assert "Sensitive response information" not in str(exc_info.value)


def test_brevo_supports_serbian_characters(brevo_env, mock_post):
    send_brevo_email(
        "user@example.com",
        "Vaš zahtev je odobren",
        "Čestitamo! Uspešno ste postali autor.",
    )

    payload = mock_post.call_args.kwargs["json"]

    assert payload["subject"] == "Vaš zahtev je odobren"
    assert payload["textContent"] == (
        "Čestitamo! Uspešno ste postali autor."
    )