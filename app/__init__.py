from flask import Flask, render_template
from werkzeug.exceptions import HTTPException

from app.config import load_config
from app.extensions import db, jwt, migrate
from app.utils.errors import ApiError
from app.utils.responses import error_response


def create_app(*, testing: bool = False) -> Flask:
    app = Flask(
        __name__,
        template_folder="../frontend/templates",
        static_folder="../frontend/static",
    )
    app.config.from_mapping(load_config(testing=testing))
    app.config["TESTING"] = testing
    db.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)

    from app.models import User

    from app.api.health import health_blueprint
    from app.api.auth import auth_blueprint
    from app.api.patients import patients_blueprint
    from app.api.health_records import health_records_blueprint
    from app.api.appointments import appointments_blueprint
    from app.api.prescriptions import prescriptions_blueprint
    from app.api.doctor_dashboard import doctor_dashboard_blueprint
    from app.api.admin import admin_blueprint
    from app.api.diabetes_risk import diabetes_risk_blueprint

    app.register_blueprint(health_blueprint, url_prefix="/api/v1")
    app.register_blueprint(auth_blueprint, url_prefix="/api/v1")
    app.register_blueprint(patients_blueprint, url_prefix="/api/v1")
    app.register_blueprint(health_records_blueprint, url_prefix="/api/v1")
    app.register_blueprint(appointments_blueprint, url_prefix="/api/v1")
    app.register_blueprint(prescriptions_blueprint, url_prefix="/api/v1")
    app.register_blueprint(doctor_dashboard_blueprint, url_prefix="/api/v1")
    app.register_blueprint(admin_blueprint, url_prefix="/api/v1")
    app.register_blueprint(diabetes_risk_blueprint, url_prefix="/api/v1")

    @app.get("/")
    def index():
        return render_template("index.html")

    jwt.unauthorized_loader(
        lambda _reason: error_response(
            code="authentication_required",
            message="A valid access token is required.",
            status_code=401,
        )
    )
    jwt.invalid_token_loader(
        lambda _reason: error_response(
            code="invalid_token",
            message="The access token is invalid.",
            status_code=401,
        )
    )
    jwt.expired_token_loader(
        lambda _header, _payload: error_response(
            code="token_expired",
            message="The access token has expired.",
            status_code=401,
        )
    )
    jwt.revoked_token_loader(
        lambda _header, _payload: error_response(
            code="token_revoked",
            message="The access token has been revoked.",
            status_code=401,
        )
    )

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

    from app.cli import register_cli_commands

    register_cli_commands(app)
    return app
