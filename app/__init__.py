from flask import Flask
from werkzeug.exceptions import HTTPException

from app.config import load_config
from app.extensions import db
from app.utils.errors import ApiError
from app.utils.responses import error_response


def create_app(*, testing: bool = False) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(load_config(testing=testing))
    app.config["TESTING"] = testing
    db.init_app(app)

    from app.api.health import health_blueprint

    app.register_blueprint(health_blueprint, url_prefix="/api/v1")

    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError):
        return error_response(
            code=error.code,
            message=error.message,
            status_code=error.status_code,
            details=error.details,
        )

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException):
        return error_response(
            code=error.name.lower().replace(" ", "_"),
            message=error.description,
            status_code=error.code or 500,
        )

    return app
