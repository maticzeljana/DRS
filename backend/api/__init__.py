from flask import Blueprint

from backend.infra.media import ImageUploadError, ImageValidationError

from .auth import auth_bp
from .authors import authors_bp
from .catches import catches_bp
from .comments import comments_bp
from .weather import weather_bp
from .errors import register_error_handlers
from .locations import favorites_bp, locations_bp
from .rankings import rankings_bp
from .users import users_bp
from .role_requests import role_requests_bp
from .admin import admin_bp

api = Blueprint("api", __name__, url_prefix="/api")
register_error_handlers(api)

@api.get("/health")
def health():
    return {"status": "ok"}


api.register_blueprint(catches_bp)
api.register_blueprint(locations_bp)
api.register_blueprint(favorites_bp)
api.register_blueprint(auth_bp)
api.register_blueprint(comments_bp)
api.register_blueprint(weather_bp)
api.register_blueprint(users_bp)
api.register_blueprint(role_requests_bp)
api.register_blueprint(admin_bp)
api.register_blueprint(rankings_bp)
api.register_blueprint(authors_bp)

@api.errorhandler(ImageValidationError)
def handle_image_validation(e):
    return {"error": str(e)}, 400


@api.errorhandler(ImageUploadError)
def handle_image_upload(e):
    return {"error": str(e)}, 502
