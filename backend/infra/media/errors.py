class ImageError(Exception):
    """Osnovna greška za rad sa slikama."""


class ImageValidationError(ImageError):
    """Fajl nije validna slika (tip, veličina, sadržaj)."""


class ImageUploadError(ImageError):
    """Skladište slika nije dostupno ili nije podešeno."""