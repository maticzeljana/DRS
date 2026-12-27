import logging
import multiprocessing
import signal
import subprocess
import sys
import time

from backend.worker.role_request_email_worker import (
    main as run_email_worker,
)


logger = logging.getLogger(__name__)

SHUTDOWN_TIMEOUT = 10
CHECK_INTERVAL = 0.5


def main() -> int:
    """Run Gunicorn and the email worker in separate processes."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    if len(sys.argv) < 2:
        raise RuntimeError("Gunicorn komanda nije prosleđena.")

    context = multiprocessing.get_context("spawn")
    stop_event = context.Event()

    shutdown_requested = False

    def handle_shutdown(signum, frame):
        nonlocal shutdown_requested
        shutdown_requested = True

    signal.signal(signal.SIGTERM, handle_shutdown)
    signal.signal(signal.SIGINT, handle_shutdown)

    worker = context.Process(
        target=run_email_worker,
        args=(stop_event,),
        name="role-request-email-worker",
    )

    server = None

    try:
        worker.start()

        logger.info(
            "Email worker started with PID %s.",
            worker.pid,
        )

        server = subprocess.Popen(sys.argv[1:])

        logger.info(
            "Gunicorn started with PID %s.",
            server.pid,
        )

        while not shutdown_requested:
            if server.poll() is not None:
                logger.error(
                    "Gunicorn exited unexpectedly with code %s.",
                    server.returncode,
                )
                return 1

            if not worker.is_alive():
                logger.error(
                    "Email worker exited unexpectedly with code %s.",
                    worker.exitcode,
                )
                return 1

            time.sleep(CHECK_INTERVAL)

        return 0

    finally:
        logger.info("Shutting down Engine and email worker.")

        stop_event.set()

        if server is not None and server.poll() is None:
            server.terminate()

            try:
                server.wait(timeout=SHUTDOWN_TIMEOUT)
            except subprocess.TimeoutExpired:
                logger.warning("Forcing Gunicorn shutdown.")
                server.kill()
                server.wait()

        if worker.pid is not None:
            worker.join(timeout=SHUTDOWN_TIMEOUT)

            if worker.is_alive():
                logger.warning("Forcing email worker shutdown.")
                worker.terminate()
                worker.join(timeout=5)

            if worker.is_alive():
                worker.kill()
                worker.join()


if __name__ == "__main__":
    raise SystemExit(main())