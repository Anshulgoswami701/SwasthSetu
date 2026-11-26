from flask import Blueprint, Response

from app.utils.responses import success_response

health_blueprint = Blueprint("health", __name__)


@health_blueprint.get("/health")
def get_health() -> tuple[Response, int]:
    return success_response({"status": "ok"})
