import json
import time

from redis import Redis


EMAIL_JOB_TTL = 86400
EMAIL_JOB_STATUS_TIMEOUT = 120


def _job_key(job_id: str) -> str:
    return f"email_job:{job_id}"


def save_job_status(
    client: Redis,
    job_id: str,
    status: str,
    error: str | None = None,
) -> None:
    """Čuva status slanja imejla u Redis-u."""

    data = {
        "job_id": job_id,
        "status": status,
        "error": error,
        "updated_at": time.time(),
    }

    client.set(
        _job_key(job_id),
        json.dumps(data),
        ex=EMAIL_JOB_TTL,
    )


def read_job_status(
    client: Redis,
    job_id: str,
) -> dict | None:
    """Vraća trenutni status slanja imejla."""

    value = client.get(_job_key(job_id))

    if value is None:
        return None

    data = json.loads(value)

    if (
        data["status"] in ("pending", "sending")
        and time.time() - data["updated_at"]
        > EMAIL_JOB_STATUS_TIMEOUT
    ):
        data["status"] = "unknown"
        data["error"] = "Worker result unavailable"

    return data