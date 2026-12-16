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
