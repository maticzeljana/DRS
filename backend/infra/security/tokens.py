from flask_jwt_extended import create_access_token


def issue_access_token(user_id: int) -> str:
    """JWT za korisnika. Identity je id kao string.

    Uloga se namerno ne stavlja u token: menja se kad admin odobri zahtev,
    pa se uvek čita iz baze. Trajanje je JWT_ACCESS_TOKEN_EXPIRES iz konfiguracije.
    """
    return create_access_token(identity=str(user_id))
