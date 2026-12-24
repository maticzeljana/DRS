from multiprocessing import get_context
from threading import BoundedSemaphore

from backend.worker.report_worker import run_report_job

TIMEOUT_SECONDS = 60
# Najviše jedan izveštaj istovremeno, da više procesa ne potroši memoriju servera.
_slot = BoundedSemaphore(1)


class ReportGenerationError(Exception):
    """PDF nije napravljen."""


class ReportBusyError(ReportGenerationError):
    """Drugi izveštaj se upravo pravi."""


def generate_pdf(data: dict) -> bytes:
    if not _slot.acquire(blocking=False):
        raise ReportBusyError("Izveštaj se već pravi. Pokušajte ponovo za nekoliko sekundi.")
    try:
        return _run_in_process(data)
    finally:
        _slot.release()


def _run_in_process(data: dict) -> bytes:
    context = get_context("spawn")
    receiver, sender = context.Pipe(duplex=False)
    process = context.Process(target=run_report_job, args=(sender, data), name="report-worker")
    try:
        process.start()
        sender.close()  
        if not receiver.poll(TIMEOUT_SECONDS):
            raise ReportGenerationError("Pravljenje izveštaja traje predugo.")
        status, pdf = receiver.recv()
    except (EOFError, OSError) as exc:
        raise ReportGenerationError("Pravljenje izveštaja nije uspelo.") from exc
    finally:
        receiver.close()
        sender.close()
        if process.pid is not None:
            process.join(5)
            if process.is_alive():
                process.kill()
                process.join()

    if status != "ok":
        raise ReportGenerationError("Pravljenje izveštaja nije uspelo.")
    return pdf
