from io import BytesIO

from flask import Flask, request

from backend.bootstrap.config import Config


def test_request_size_limit_allows_5mb_image_and_rejects_more():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = Config.MAX_CONTENT_LENGTH

    @app.post("/upload")
    def upload():
        return {"files": len(request.files)}

    client = app.test_client()

    def post(size):
        data = {"image": (BytesIO(b"x" * size), "a.jpg")}
        return client.post("/upload", data=data, content_type="multipart/form-data")

    assert post(5 * 1024 * 1024).status_code == 200
    assert post(7 * 1024 * 1024).status_code == 413
