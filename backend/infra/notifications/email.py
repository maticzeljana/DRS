# STUB(Nikolina): privremeno samo ispisuje imejl u konzolu.
# Nikolina popunjava telo (slanje preko worker procesa), potpis ostaje isti.
def send_email(to: str, subject: str, body: str) -> None:
    print(f"[STUB send_email] to={to} subject={subject}\n{body}")
