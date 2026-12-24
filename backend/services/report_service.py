from datetime import datetime, timezone

from sqlalchemy import func, select

from backend.bootstrap.extensions import db
from backend.domain import ServiceUnavailableError
from backend.infra.persistence.models.catch import Catch
from backend.infra.reports.process import ReportGenerationError, generate_pdf
from backend.services import author_ranking_service

TOP_AUTHORS = 5


def most_common_species(counts) -> dict | None:
    totals: dict[str, int] = {}
    for species, count in counts:
        name = " ".join(species.split()).casefold()
        if name:
            totals[name] = totals.get(name, 0) + count
    if not totals:
        return None
    best = max(totals.values())
    names = sorted(name.capitalize() for name, count in totals.items() if count == best)
    return {"names": names, "count": best}


def collect_report_data() -> dict:
    counts = db.session.execute(
        select(Catch.species, func.count()).group_by(Catch.species)
    ).all()
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%d.%m.%Y. %H:%M UTC"),
        "top_authors": author_ranking_service.get_top_authors(TOP_AUTHORS),
        "top_species": most_common_species(counts),
        "total_catches": sum(count for _, count in counts),
    }


def build_report() -> bytes:
    data = collect_report_data()
    db.session.remove()
    try:
        return generate_pdf(data)
    except ReportGenerationError as exc:
        raise ServiceUnavailableError(str(exc)) from exc
