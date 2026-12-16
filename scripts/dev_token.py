"""Ispisuje JWT za razvoj, dok prijava (login) ne postoji.

    python -m scripts.dev_token                          # test autor
    python -m scripts.dev_token angler@fishing.local     # neki drugi korisnik

Token važi 24 sata. U brauzeru ga stavi u konzoli:
    localStorage.setItem('token', '...nalepi token...')
"""
import sys
from datetime import timedelta

from flask_jwt_extended import create_access_token

from backend.bootstrap import create_app
from backend.infra.persistence.models import User

email = sys.argv[1] if len(sys.argv) > 1 else "author@fishing.local"

app = create_app()
with app.app_context():
    user = User.query.filter_by(email=email).first()
    if user is None:
        sys.exit(f"Korisnik {email} ne postoji. Pokreni seed.")
    # Identity je id korisnika kao string (dogovor tima).
    print(create_access_token(identity=str(user.id), expires_delta=timedelta(hours=24)))