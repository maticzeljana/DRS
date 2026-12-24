from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

# Font ide uz kod, da š, č i ć rade isto na Windows-u, u Docker-u i na Render-u.
FONTS = Path(__file__).parent / "fonts"
FONT, BOLD = "DejaVuSans", "DejaVuSans-Bold"

TITLE = ParagraphStyle("title", fontName=BOLD, fontSize=16, leading=20, spaceAfter=6)
HEADING = ParagraphStyle("heading", fontName=BOLD, fontSize=12, leading=16, spaceBefore=14, spaceAfter=6)
TEXT = ParagraphStyle("text", fontName=FONT, fontSize=10, leading=14)


def _register_fonts() -> None:
    for name in (FONT, BOLD):
        pdfmetrics.registerFont(TTFont(name, str(FONTS / f"{name}.ttf")))


def _text(value, style=TEXT) -> Paragraph:
    # Paragraph tumači oznake, pa se korisnički unos (imena, vrste) mora escape-ovati.
    return Paragraph(escape(str(value)), style)


def _authors_table(authors: list[dict]) -> Table:
    rows = [["Mesto", "Autor", "Prosečna ocena", "Ocenjene lokacije"]]
    for place, author in enumerate(authors, start=1):
        rows.append([
            f"{place}.",
            _text(f"{author['first_name']} {author['last_name']}"),
            f"{author['average_rating']:.2f}",
            str(author["rated_locations"]),
        ])
    table = Table(rows, colWidths=[1.6 * cm, 7.4 * cm, 3.5 * cm, 4 * cm], repeatRows=1)
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), FONT),
        ("FONTNAME", (0, 0), (-1, 0), BOLD),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6eef5")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return table


def render_report(data: dict) -> bytes:
    _register_fonts()
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=A4, title="Izveštaj platforme",
        leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
    )

    species = data["top_species"]
    if species:
        names = ", ".join(species["names"])
        most_caught = f"{names} (broj ulova: {species['count']})"
    else:
        most_caught = "Nema zabeleženih ulova."

    document.build([
        _text("Izveštaj platforme za ribolovce", TITLE),
        _text(f"Napravljen: {data['generated_at']}"),
        _text("Top 5 autora po prosečnoj oceni lokacija", HEADING),
        _authors_table(data["top_authors"]) if data["top_authors"]
        else _text("Nema ocenjenih autora."),
        _text("Najčešće ulovljena vrsta ribe", HEADING),
        _text(most_caught),
        _text("Ukupan broj zabeleženih ulova", HEADING),
        _text(data["total_catches"]),
        Spacer(1, cm),
    ])
    return buffer.getvalue()
