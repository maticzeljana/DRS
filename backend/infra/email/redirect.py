
import os

DEFAULT_TEST_DOMAIN = "fishing.local"


def delivery_address(to: str) -> str:
    """Adresa na koju poruka stvarno treba da se isporuči."""
    inbox = os.getenv("EMAIL_REDIRECT_TO", "").strip()
    domain = os.getenv("EMAIL_REDIRECT_DOMAIN", "").strip() or DEFAULT_TEST_DOMAIN

    if inbox and to.strip().lower().endswith(f"@{domain.lower()}"):
        return inbox

    return to
