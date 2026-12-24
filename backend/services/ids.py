"""Pomoćno za id-jeve koji dolaze iz URL-a."""

# Najveća vrednost PostgreSQL kolone INTEGER. Veći broj iz URL-a (npr. 99999999999)
# ne može da postoji u bazi, a poslat u upit izaziva grešku baze (500).
# Ista granica se koristi i u admin_user_service.py.
MAX_DB_ID = 2_147_483_647


def is_db_id(value: int) -> bool:
    """True ako broj može biti id u bazi (1 .. MAX_DB_ID)."""
    return 0 < value <= MAX_DB_ID
