from flask import Blueprint

from backend.infra.media import ImageUploadError, ImageValidationError

api = Blueprint("api", __name__, url_prefix="/api")


@api.get("/health")
def health():
    return {"status": "ok"}


# Blueprint-ovi članica (svaka dodaje jednu liniju)
from backend.api.catches import catches_bp  # noqa: E402

api.register_blueprint(catches_bp)


@api.errorhandler(ImageValidationError)
def handle_image_validation(e):
    return {"error": str(e)}, 400


@api.errorhandler(ImageUploadError)
def handle_image_upload(e):
    return {"error": str(e)}, 502


from backend.api.comments import comments_bp  # noqa: E402

api.register_blueprint(comments_bp)