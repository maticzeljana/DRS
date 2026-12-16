from marshmallow import ValidationError
from werkzeug.exceptions import HTTPException

from backend.domain import (
    AuthenticationError,
    ConflictError,
    DomainError,
    NotFoundError,
    PermissionDeniedError,
)

DOMAIN_STATUS = {
    ConflictError: 409,
    NotFoundError: 404,
    AuthenticationError: 401,
    PermissionDeniedError: 403,
}

HTTP_MESSAGES = {
    400: "Neispravan zahtev.",
    404: "Resurs nije pronađen.",
    405: "Metoda nije dozvoljena za ovu rutu.",
    415: "Neispravan tip sadržaja, očekuje se JSON.",
    500: "Greška na serveru. Pokušajte ponovo kasnije.",
}


def register_error_handlers(blueprint) -> None:
    # app_errorhandler važi za celu aplikaciju, pa i za 404 na nepoznatoj ruti.
    @blueprint.app_errorhandler(ValidationError)
    def handle_validation(err: ValidationError):
        return {"error": "Neispravni podaci.", "details": err.messages}, 400

    @blueprint.app_errorhandler(DomainError)
    def handle_domain(err: DomainError):
        status = next(
            (code for cls, code in DOMAIN_STATUS.items() if isinstance(err, cls)), 400
        )
        return {"error": err.message}, status

    @blueprint.app_errorhandler(HTTPException)
    def handle_http(err: HTTPException):
        status = err.code or 500
        return {"error": HTTP_MESSAGES.get(status, err.description)}, status
