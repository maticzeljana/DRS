import signal
import subprocess
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from backend import run_with_worker


@pytest.fixture
def supervisor(monkeypatch):
    context = MagicMock()
    worker = MagicMock()
    server = MagicMock()
    stop_event = MagicMock()

    worker.pid = 100
    worker.exitcode = None
    worker.is_alive.return_value = False

    server.pid = 200
    server.poll.return_value = None

    context.Process.return_value = worker
    context.Event.return_value = stop_event

    get_context = MagicMock(return_value=context)
    popen = MagicMock(return_value=server)

    handlers = {}

    def register_signal(signum, handler):
        handlers[signum] = handler

    def request_shutdown(_seconds):
        handlers[signal.SIGTERM](signal.SIGTERM, None)

    monkeypatch.setattr(
        run_with_worker.multiprocessing,
        "get_context",
        get_context,
    )

    monkeypatch.setattr(
        run_with_worker.subprocess,
        "Popen",
        popen,
    )

    monkeypatch.setattr(
        run_with_worker.signal,
        "signal",
        register_signal,
    )

    monkeypatch.setattr(
        run_with_worker.time,
        "sleep",
        request_shutdown,
    )

    monkeypatch.setattr(
        run_with_worker.sys,
        "argv",
        [
            "run_with_worker.py",
            "gunicorn",
            "--workers",
            "1",
            "backend.bootstrap:create_app()",
        ],
    )

    return SimpleNamespace(
        context=context,
        worker=worker,
        server=server,
        stop_event=stop_event,
        get_context=get_context,
        popen=popen,
        handlers=handlers,
    )


def test_rejects_missing_server_command(monkeypatch, supervisor):
    monkeypatch.setattr(
        run_with_worker.sys,
        "argv",
        ["run_with_worker.py"],
    )

    with pytest.raises(RuntimeError, match="Gunicorn"):
        run_with_worker.main()

    supervisor.worker.start.assert_not_called()
    supervisor.popen.assert_not_called()


def test_starts_worker_and_gunicorn(supervisor):
    supervisor.worker.is_alive.side_effect = [True, False, False]
    result = run_with_worker.main()

    assert result == 0

    supervisor.get_context.assert_called_once_with("spawn")

    supervisor.context.Process.assert_called_once_with(
        target=run_with_worker.run_email_worker,
        args=(supervisor.stop_event,),
        name="role-request-email-worker",
    )

    supervisor.worker.start.assert_called_once()

    supervisor.popen.assert_called_once_with(
        [
            "gunicorn",
            "--workers",
            "1",
            "backend.bootstrap:create_app()",
        ]
    )


def test_registers_shutdown_signals(supervisor):
    supervisor.worker.is_alive.side_effect = [True, False, False]

    run_with_worker.main()

    assert signal.SIGTERM in supervisor.handlers
    assert signal.SIGINT in supervisor.handlers


def test_graceful_shutdown(supervisor):
    supervisor.worker.is_alive.side_effect = [True, False, False]

    result = run_with_worker.main()

    assert result == 0

    supervisor.stop_event.set.assert_called_once()
    supervisor.server.terminate.assert_called_once()

    supervisor.server.wait.assert_called_once_with(
        timeout=run_with_worker.SHUTDOWN_TIMEOUT
    )

    supervisor.worker.join.assert_called_once_with(
        timeout=run_with_worker.SHUTDOWN_TIMEOUT
    )

    supervisor.worker.terminate.assert_not_called()
    supervisor.worker.kill.assert_not_called()
    supervisor.server.kill.assert_not_called()


def test_detects_unexpected_worker_exit(supervisor):
    supervisor.worker.is_alive.return_value = False
    supervisor.worker.exitcode = 1

    result = run_with_worker.main()

    assert result == 1

    supervisor.stop_event.set.assert_called_once()
    supervisor.server.terminate.assert_called_once()


def test_detects_unexpected_gunicorn_exit(supervisor):
    supervisor.server.poll.return_value = 1
    supervisor.server.returncode = 1

    result = run_with_worker.main()

    assert result == 1

    supervisor.stop_event.set.assert_called_once()
    supervisor.server.terminate.assert_not_called()

    supervisor.worker.join.assert_called_once_with(
        timeout=run_with_worker.SHUTDOWN_TIMEOUT
    )


def test_forces_gunicorn_shutdown_after_timeout(supervisor):
    supervisor.worker.is_alive.side_effect = [True, False, False]
    supervisor.server.wait.side_effect = [
        subprocess.TimeoutExpired(
            cmd="gunicorn",
            timeout=run_with_worker.SHUTDOWN_TIMEOUT,
        ),
        0,
    ]

    result = run_with_worker.main()

    assert result == 0

    supervisor.server.terminate.assert_called_once()
    supervisor.server.kill.assert_called_once()

    assert supervisor.server.wait.call_count == 2


def test_terminates_unresponsive_email_worker(supervisor):
    supervisor.worker.is_alive.side_effect = [
        True,
        True,
        False,
    ]

    result = run_with_worker.main()

    assert result == 0

    supervisor.stop_event.set.assert_called_once()
    supervisor.worker.terminate.assert_called_once()
    supervisor.worker.kill.assert_not_called()

    assert supervisor.worker.join.call_count == 2


def test_kills_email_worker_if_termination_fails(supervisor):
    supervisor.worker.is_alive.side_effect = [
        True,
        True,
        True,
    ]

    result = run_with_worker.main()

    assert result == 0

    supervisor.worker.terminate.assert_called_once()
    supervisor.worker.kill.assert_called_once()

    assert supervisor.worker.join.call_count == 3


def test_cleans_up_worker_if_gunicorn_fails_to_start(supervisor):
    supervisor.popen.side_effect = OSError(
        "Gunicorn failed to start"
    )

    with pytest.raises(OSError, match="Gunicorn failed to start"):
        run_with_worker.main()

    supervisor.worker.start.assert_called_once()
    supervisor.stop_event.set.assert_called_once()

    supervisor.worker.join.assert_called_once_with(
        timeout=run_with_worker.SHUTDOWN_TIMEOUT
    )