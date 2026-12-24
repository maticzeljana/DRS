import logging

from backend.infra.reports.pdf import render_report

logger = logging.getLogger(__name__)


def run_report_job(connection, data: dict) -> None:
    try:
        connection.send(("ok", render_report(data)))
    except Exception:
        logger.exception("Pravljenje PDF izveštaja nije uspelo")
        connection.send(("error", None))
    finally:
        connection.close()
