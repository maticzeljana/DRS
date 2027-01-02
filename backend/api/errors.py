from marshmallow import ValidationError
from werkzeug.exceptions import HTTPException

from backend.domain import (
    AuthenticationError,
    ConflictError,
    DomainError,
    InvalidFieldError,
    NotFoundError,
    PermissionDeniedError,
    ServiceUnavailableError,
    TooManyRequestsError,
)

DOMAIN_STATUS = {
    ConflictError: 409,
    NotFoundError: 404,
    AuthenticationError: 401,
    PermissionDeniedError: 403,
    TooManyRequestsError: 429,
    ServiceUnavailableError: 503,
}

HTTP_MESSAGES = {
    400: "Neispravan zahtev.",
    404: "Resurs nije pronađen.",
    405: "Metoda nije dozvoljena za ovu rutu.",
    413: "Zahtev je prevelik. Slika može imati najviše 5 MB.",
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
        body = {"error": err.message}
        headers = {}
        if isinstance(err, InvalidFieldError):
            body = {"error": "Neispravni podaci.", "details": {err.field: [err.message]}}
        if isinstance(err, TooManyRequestsError):
            body["retry_after"] = err.retry_after
            headers["Retry-After"] = str(err.retry_after)
        return body, status, headers

    @blueprint.app_errorhandler(HTTPException)
    def handle_http(err: HTTPException):
        status = err.code or 500
        return {"error": HTTP_MESSAGES.get(status, err.description)}, status
