from flask import Blueprint

api = Blueprint("api", __name__, url_prefix="/api")


@api.get("/health")
def health():
    return {"status": "ok"}


# Blueprint-ovi članica (svaka dodaje jednu liniju)
from backend.api.catches import catches_bp  # noqa: E402

api.register_blueprint(catches_bp)
