import smtplib
from unittest.mock import MagicMock

import pytest

from backend.infra.notifications import email
from backend.worker import email_worker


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

    monkeypatch.setattr(
        email_worker, "Redis", redis_factory
    )

    sender = MagicMock()

    monkeypatch.setattr(
        email_worker, "send_email_worker", sender
    )

    email_worker.run_email_job(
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

    monkeypatch.setattr(
        email_worker, "Redis", redis_factory
    )

    monkeypatch.setattr(
        email_worker,
        "send_email_worker",
        MagicMock(side_effect=error),
    )

    email_worker.run_email_job(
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