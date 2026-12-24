from types import SimpleNamespace

import pytest

from backend.domain import UserRole
from backend.infra.reports import process
from backend.infra.reports.pdf import render_report
from backend.infra.security import auth
from backend.services import report_service

DATA = {
    "generated_at": "24.12.2026. 12:00 UTC",
    "top_authors": [
        {
            "author_id": 1,
            "first_name": "Željko <b>",
            "last_name": "Šćekić & Čović",
            "average_rating": 4.5,
            "rated_locations": 2,
        }
    ],
    "top_species": {"names": ["Šaran"], "count": 3},
    "total_catches": 7,
}
EMPTY = {**DATA, "top_authors": [], "top_species": None, "total_catches": 0}


def test_species_ignores_case_and_spaces():
    counts = [("Šaran", 2), (" šaran ", 1), ("Som", 2)]
    assert report_service.most_common_species(counts) == {"names": ["Šaran"], "count": 3}


def test_species_tie_returns_all():
    counts = [("som", 2), ("Smuđ", 2), ("Štuka", 1)]
    assert report_service.most_common_species(counts) == {"names": ["Smuđ", "Som"], "count": 2}


def test_species_without_catches():
    assert report_service.most_common_species([]) is None


@pytest.mark.parametrize("data", [DATA, EMPTY])
def test_render_returns_pdf(data):
    assert render_report(data).startswith(b"%PDF")


def test_pdf_is_generated_in_separate_process():
    assert process.generate_pdf(DATA).startswith(b"%PDF")


def test_broken_data_is_reported_as_error():
    with pytest.raises(process.ReportGenerationError):
        process.generate_pdf({})
    # Posle greške sledeći izveštaj i dalje može da se napravi.
    assert process.generate_pdf(EMPTY).startswith(b"%PDF")


def test_second_report_at_the_same_time_is_rejected():
    assert process._slot.acquire(blocking=False)
    try:
        with pytest.raises(process.ReportBusyError):
            process.generate_pdf(DATA)
    finally:
        process._slot.release()


def _login_as(monkeypatch, role):
    user = SimpleNamespace(id=1, has_role=lambda *roles: role in roles)
    monkeypatch.setattr(auth, "_load_user", lambda: user)


def test_report_requires_login(client):
    assert client.get("/api/admin/report").status_code == 401


@pytest.mark.parametrize("role", [UserRole.ANGLER, UserRole.AUTHOR])
def test_report_is_forbidden_for_non_admin(client, monkeypatch, role):
    _login_as(monkeypatch, role)
    assert client.get("/api/admin/report").status_code == 403


def test_admin_downloads_report(client, monkeypatch):
    _login_as(monkeypatch, UserRole.ADMIN)
    monkeypatch.setattr(report_service, "build_report", lambda: b"%PDF-test")
    response = client.get("/api/admin/report")
    assert response.status_code == 200
    assert response.mimetype == "application/pdf"
    assert "izvestaj.pdf" in response.headers["Content-Disposition"]
    assert response.data == b"%PDF-test"
