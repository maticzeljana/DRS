class DomainError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class ConflictError(DomainError):
    """409: npr. imejl već postoji."""


class NotFoundError(DomainError):
    """404: traženi resurs ne postoji."""


class AuthenticationError(DomainError):
    """401: neispravni kredencijali ili nevažeći token."""


class PermissionDeniedError(DomainError):
    """403: korisnik nema pravo na ovu akciju."""


class TooManyRequestsError(DomainError):
    """429: previše neuspešnih pokušaja; retry_after je broj sekundi do sledećeg pokušaja."""

    def __init__(self, message: str, retry_after: int):
        super().__init__(message)
        self.retry_after = retry_after


class ServiceUnavailableError(DomainError):
    """503: neophodna usluga (npr. Redis) trenutno nije dostupna."""


class InvalidFieldError(DomainError):
    """400: vrednost jednog polja je neispravna (npr. pogrešna trenutna lozinka). Klijent dobija
    {"error": ..., "details": {polje: [poruka]}}. Namerno nije 401, jer 401 znači istek sesije."""

    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field
