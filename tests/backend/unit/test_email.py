import smtplib
from unittest.mock import MagicMock

import pytest

from backend.infra.email import process as email_process
from backend.infra.email import service as email
from backend.infra.email import provider as email_provider

@pytest.fixture(autouse=True)
def force_smtp_provider(monkeypatch):
    """Ensure SMTP tests always use the SMTP provider."""
    monkeypatch.setenv("EMAIL_PROVIDER", "smtp")

def test_send_email_returns_job_id(
    app, fake_redis, monkeypatch
):
    context = MagicMock()
    monkeypatch.setattr(
        email, "get_context", lambda _: context
    )

    with app.app_context():
        job_id = email.send_email(
            "test@example.com", "Test", "Poruka"
        )

        result = email.get_email_job_status(job_id)

        assert result["status"] == "pending"
        assert result["job_id"] == job_id

    context.Process.return_value.start.assert_called_once()


def test_process_start_failure(
    app, fake_redis, monkeypatch
):
    context = MagicMock()
    context.Process.return_value.start.side_effect = (
        OSError("Process startup failed")
    )

    monkeypatch.setattr(
        email, "get_context", lambda _: context
    )

    with app.app_context():
        with pytest.raises(email.EmailSubmissionError):
            email.send_email(
                "test@example.com", "Test", "Poruka"
            )

        keys = fake_redis.keys("email_job:*")
        assert len(keys) == 1

        job_id = keys[0].split(":", 1)[1]
        result = email.get_email_job_status(job_id)

        assert result["status"] == "failed"
        assert result["error"] == "OSError"


def test_email_job_success(
    app, fake_redis, monkeypatch
):
    redis_factory = MagicMock()
    redis_factory.from_url.return_value.__enter__.return_value = (
        fake_redis
    )

    monkeypatch.setattr(email_process, "Redis", redis_factory)

    sender = MagicMock()

    monkeypatch.setattr(email_process, "send_email_worker", sender)

    email_process.run_email_job(
        "test-job",
        "redis://localhost:6379/15",
        "test@example.com",
        "Test",
        "Poruka",
    )

    with app.app_context():
        result = email.get_email_job_status("test-job")

    assert result["status"] == "sent"
    assert result["error"] is None
    sender.assert_called_once()


@pytest.mark.parametrize(
    "error",
    [
        smtplib.SMTPAuthenticationError(
            535, b"Authentication failed"
        ),
        smtplib.SMTPConnectError(
            421, b"Connection failed"
        ),
        TimeoutError("SMTP timeout"),
    ],
)
def test_email_job_failure(
    app, fake_redis, monkeypatch, error
):
    redis_factory = MagicMock()
    redis_factory.from_url.return_value.__enter__.return_value = (
        fake_redis
    )

    monkeypatch.setattr(email_process, "Redis", redis_factory)

    monkeypatch.setattr(
        email_process,
        "send_email_worker",
        MagicMock(side_effect=error),
    )

    email_process.run_email_job(
        "failed-job",
        "redis://localhost:6379/15",
        "test@example.com",
        "Test",
        "Poruka",
    )

    with app.app_context():
        result = email.get_email_job_status("failed-job")

    assert result["status"] == "failed"
    assert result["error"] == type(error).__name__

@pytest.fixture
def smtp_config(monkeypatch):
    config = {
        "SMTP_HOST": "smtp.example.com",
        "SMTP_PORT": "587",
        "SMTP_FROM": "test@example.com",
        "SMTP_USERNAME": "test-user",
        "SMTP_PASSWORD": "test-password",
        "SMTP_USE_TLS": "true",
        "SMTP_USE_SSL": "false",
        "SMTP_TIMEOUT": "10",
    }

    for name, value in config.items():
        monkeypatch.setenv(name, value)


@pytest.mark.parametrize(
    "changes",
    [
        {"SMTP_USE_SSL": "true"},
        {"SMTP_USE_TLS": "invalid"},
        {"SMTP_HOST": ""},
        {"SMTP_FROM": ""},
        {"SMTP_PASSWORD": ""},
        {"SMTP_USE_TLS": "false"},
        {"SMTP_PORT": "invalid"},
        {"SMTP_PORT": "0"},
        {"SMTP_PORT": "65536"},
        {"SMTP_TIMEOUT": "0"},
        {"SMTP_TIMEOUT": "nan"},
    ],
    ids=[
        "conflicting-tls-and-ssl",
        "invalid-boolean",
        "missing-host",
        "missing-sender",
        "incomplete-credentials",
        "unencrypted-authentication",
        "invalid-port",
        "zero-port",
        "port-out-of-range",
        "invalid-timeout",
        "non-finite-timeout",
    ],
)
def test_invalid_smtp_configuration(
    smtp_config, monkeypatch, changes
):
    for name, value in changes.items():
        monkeypatch.setenv(name, value)

    smtp = MagicMock()
    smtp_ssl = MagicMock()

    monkeypatch.setattr(
        email_provider.smtplib, "SMTP", smtp
    )

    monkeypatch.setattr(
        email_provider.smtplib, "SMTP_SSL", smtp_ssl
    )

    with pytest.raises(email_provider.SMTPConfigurationError):
        email_provider.send_email_worker(
            "recipient@example.com",
            "Test",
            "Poruka",
        )

    # Neispravna konfiguracija mora biti odbijena
    # pre uspostavljanja SMTP konekcije.
    smtp.assert_not_called()
    smtp_ssl.assert_not_called()

@pytest.fixture
def mock_smtp(monkeypatch):
    smtp = MagicMock()
    smtp_ssl = MagicMock()

    monkeypatch.setattr(
        email_provider.smtplib, "SMTP", smtp
    )

    monkeypatch.setattr(
        email_provider.smtplib, "SMTP_SSL", smtp_ssl
    )

    return smtp, smtp_ssl

def test_send_email_with_tls(smtp_config, mock_smtp):
    smtp, smtp_ssl = mock_smtp
    server = smtp.return_value.__enter__.return_value

    email_provider.send_email_worker(
        "recipient@example.com",
        "Test subject",
        "Test message",
    )

    smtp.assert_called_once_with(
        "smtp.example.com",
        587,
        timeout=10,
    )

    smtp_ssl.assert_not_called()

    server.starttls.assert_called_once()

    server.login.assert_called_once_with(
        "test-user",
        "test-password",
    )

    server.send_message.assert_called_once()

    # Provera redosleda SMTP operacija.
    assert [call[0] for call in server.method_calls] == [
        "starttls",
        "login",
        "send_message",
    ]

    # Provera sadržaja poruke.
    message = server.send_message.call_args.args[0]

    assert message["From"] == "test@example.com"
    assert message["To"] == "recipient@example.com"
    assert message["Subject"] == "Test subject"
    assert message.get_content().strip() == "Test message"

def test_send_email_with_ssl(
    smtp_config, mock_smtp, monkeypatch
):
    monkeypatch.setenv("SMTP_USE_SSL", "true")
    monkeypatch.setenv("SMTP_USE_TLS", "false")
    monkeypatch.setenv("SMTP_PORT", "465")

    smtp, smtp_ssl = mock_smtp

    server = (
        smtp_ssl.return_value.__enter__.return_value
    )

    email_provider.send_email_worker(
        "recipient@example.com",
        "Test subject",
        "Test message",
    )

    smtp.assert_not_called()
    smtp_ssl.assert_called_once()

    args = smtp_ssl.call_args.args
    kwargs = smtp_ssl.call_args.kwargs

    assert args == ("smtp.example.com", 465)
    assert kwargs["timeout"] == 10
    assert kwargs["context"] is not None

    server.starttls.assert_not_called()

    server.login.assert_called_once_with(
        "test-user",
        "test-password",
    )

    server.send_message.assert_called_once()

    assert [call[0] for call in server.method_calls] == [
        "login",
        "send_message",
    ]

def test_send_email_without_authentication(
    smtp_config, mock_smtp, monkeypatch
):
    monkeypatch.setenv("SMTP_USERNAME", "")
    monkeypatch.setenv("SMTP_PASSWORD", "")

    smtp, _ = mock_smtp

    server = smtp.return_value.__enter__.return_value

    email_provider.send_email_worker(
        "recipient@example.com",
        "Test subject",
        "Test message",
    )

    server.starttls.assert_called_once()
    server.login.assert_not_called()
    server.send_message.assert_called_once()

@pytest.mark.parametrize(
    "stage,error",
    [
        (
            "connect",
            smtplib.SMTPConnectError(
                421, b"Connection failed"
            ),
        ),
        (
            "connect",
            TimeoutError("SMTP timeout"),
        ),
        (
            "starttls",
            smtplib.SMTPNotSupportedError(
                "STARTTLS not supported"
            ),
        ),
        (
            "login",
            smtplib.SMTPAuthenticationError(
                535, b"Authentication failed"
            ),
        ),
        (
            "send_message",
            smtplib.SMTPRecipientsRefused(
                {
                    "recipient@example.com": (
                        550, b"Recipient rejected"
                    )
                }
            ),
        ),
    ],
    ids=[
        "connection-failure",
        "connection-timeout",
        "starttls-failure",
        "authentication-failure",
        "recipient-rejected",
    ],
)
def test_smtp_errors_are_propagated(
    smtp_config, mock_smtp, stage, error
):
    smtp, _ = mock_smtp

    server = smtp.return_value.__enter__.return_value

    if stage == "connect":
        smtp.side_effect = error
    else:
        getattr(server, stage).side_effect = error

    with pytest.raises(type(error)) as exc:
        email_provider.send_email_worker(
            "recipient@example.com",
            "Test subject",
            "Test message",
        )

    assert exc.value is error

    if stage in ("connect", "starttls"):
        server.login.assert_not_called()

    if stage != "send_message":
        server.send_message.assert_not_called()

@pytest.mark.parametrize(
    "smtp_error,expected_status,expected_error",
    [
        (None, "sent", None),
        (
            smtplib.SMTPAuthenticationError(
                535, b"Authentication failed"
            ),
            "failed",
            "SMTPAuthenticationError",
        ),
    ],
    ids=[
        "smtp-success-recorded",
        "smtp-failure-recorded",
    ],
)
def test_smtp_result_is_saved_to_redis(
    app,
    fake_redis,
    smtp_config,
    mock_smtp,
    monkeypatch,
    smtp_error,
    expected_status,
    expected_error,
):
    smtp, _ = mock_smtp

    server = smtp.return_value.__enter__.return_value

    if smtp_error is not None:
        server.login.side_effect = smtp_error

    redis_factory = MagicMock()

    redis_factory.from_url.return_value.__enter__.return_value = (
        fake_redis
    )

    monkeypatch.setattr(
        email_process, "Redis", redis_factory
    )

    email_process.run_email_job(
        "smtp-test-job",
        "redis://localhost:6379/15",
        "recipient@example.com",
        "Test subject",
        "Test message",
    )

    with app.app_context():
        result = email.get_email_job_status(
            "smtp-test-job"
        )

    assert result["status"] == expected_status
    assert result["error"] == expected_error

    if smtp_error is None:
        server.send_message.assert_called_once()
    else:
        server.send_message.assert_not_called()