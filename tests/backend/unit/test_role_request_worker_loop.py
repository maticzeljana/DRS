from unittest.mock import MagicMock, call, patch

import pytest

from backend.worker import role_request_email_worker as worker


@pytest.fixture
def worker_dependencies():
    with (
        patch.object(worker, "create_app") as create_app,
        patch.object(worker, "process_next_email") as process_email,
        patch.object(worker.time, "sleep") as sleep,
    ):
        app = MagicMock()
        create_app.return_value = app

        yield app, process_email, sleep


def test_worker_stops_when_event_already_set(worker_dependencies):
    app, process_email, sleep = worker_dependencies

    stop_event = MagicMock()
    stop_event.is_set.return_value = True

    worker.main(stop_event)

    process_email.assert_not_called()
    stop_event.wait.assert_not_called()
    sleep.assert_not_called()


def test_worker_waits_when_no_email_available(worker_dependencies):
    app, process_email, sleep = worker_dependencies

    stop_event = MagicMock()
    stop_event.is_set.side_effect = [False, True]

    process_email.return_value = False

    worker.main(stop_event)

    process_email.assert_called_once()

    stop_event.wait.assert_called_once_with(
        worker.POLL_INTERVAL_SECONDS
    )

    sleep.assert_not_called()


def test_worker_processes_email_without_waiting(worker_dependencies):
    app, process_email, sleep = worker_dependencies

    stop_event = MagicMock()
    stop_event.is_set.side_effect = [False, True]

    process_email.return_value = True

    worker.main(stop_event)

    process_email.assert_called_once()
    stop_event.wait.assert_not_called()
    sleep.assert_not_called()


def test_worker_processes_multiple_emails(worker_dependencies):
    app, process_email, sleep = worker_dependencies

    stop_event = MagicMock()
    stop_event.is_set.side_effect = [
        False,
        False,
        False,
        True,
    ]

    process_email.side_effect = [True, True, False]

    worker.main(stop_event)

    assert process_email.call_count == 3

    stop_event.wait.assert_called_once_with(
        worker.POLL_INTERVAL_SECONDS
    )

    sleep.assert_not_called()


def test_worker_recovers_after_processing_error(worker_dependencies):
    app, process_email, sleep = worker_dependencies

    stop_event = MagicMock()
    stop_event.is_set.side_effect = [False, False, True]

    process_email.side_effect = [
        RuntimeError("Temporary database error"),
        True,
    ]

    with patch.object(worker.logger, "exception") as log_error:
        worker.main(stop_event)

    assert process_email.call_count == 2

    log_error.assert_called_once_with(
        "Email worker encountered an error."
    )

    stop_event.wait.assert_called_once_with(
        worker.POLL_INTERVAL_SECONDS
    )

    sleep.assert_not_called()


def test_worker_waits_after_repeated_errors(worker_dependencies):
    app, process_email, sleep = worker_dependencies

    stop_event = MagicMock()
    stop_event.is_set.side_effect = [False, False, True]

    process_email.side_effect = [
        RuntimeError("First failure"),
        RuntimeError("Second failure"),
    ]

    with patch.object(worker.logger, "exception") as log_error:
        worker.main(stop_event)

    assert process_email.call_count == 2
    assert log_error.call_count == 2

    assert stop_event.wait.call_args_list == [
        call(worker.POLL_INTERVAL_SECONDS),
        call(worker.POLL_INTERVAL_SECONDS),
    ]

    sleep.assert_not_called()


def test_worker_uses_application_context(worker_dependencies):
    app, process_email, sleep = worker_dependencies

    stop_event = MagicMock()
    stop_event.is_set.side_effect = [False, False, True]

    process_email.side_effect = [True, False]

    worker.main(stop_event)

    assert app.app_context.call_count == 2

    context = app.app_context.return_value

    assert context.__enter__.call_count == 2
    assert context.__exit__.call_count == 2


def test_worker_handles_keyboard_interrupt(worker_dependencies):
    app, process_email, sleep = worker_dependencies

    stop_event = MagicMock()
    stop_event.is_set.return_value = False

    process_email.side_effect = KeyboardInterrupt()

    with patch.object(worker.logger, "info") as log_info:
        worker.main(stop_event)

    process_email.assert_called_once()

    log_info.assert_any_call(
        "Role request email worker stopped."
    )

    stop_event.wait.assert_not_called()
    sleep.assert_not_called()


def test_standalone_worker_uses_sleep(worker_dependencies):
    app, process_email, sleep = worker_dependencies

    process_email.side_effect = [
        False,
        KeyboardInterrupt(),
    ]

    worker.main()

    assert process_email.call_count == 2

    sleep.assert_called_once_with(
        worker.POLL_INTERVAL_SECONDS
    )


def test_standalone_worker_processes_without_delay(
    worker_dependencies,
):
    app, process_email, sleep = worker_dependencies

    process_email.side_effect = [
        True,
        True,
        KeyboardInterrupt(),
    ]

    worker.main()

    assert process_email.call_count == 3
    sleep.assert_not_called()


def test_standalone_worker_recovers_after_error(
    worker_dependencies,
):
    app, process_email, sleep = worker_dependencies

    process_email.side_effect = [
        RuntimeError("Temporary failure"),
        KeyboardInterrupt(),
    ]

    with patch.object(worker.logger, "exception") as log_error:
        worker.main()

    assert process_email.call_count == 2

    log_error.assert_called_once_with(
        "Email worker encountered an error."
    )

    sleep.assert_called_once_with(
        worker.POLL_INTERVAL_SECONDS
    )


def test_worker_logs_startup_and_shutdown(worker_dependencies):
    app, process_email, sleep = worker_dependencies

    stop_event = MagicMock()
    stop_event.is_set.return_value = True

    with patch.object(worker.logger, "info") as log_info:
        worker.main(stop_event)

    log_info.assert_has_calls(
        [
            call("Role request email worker started."),
            call("Role request email worker stopped."),
        ]
    )