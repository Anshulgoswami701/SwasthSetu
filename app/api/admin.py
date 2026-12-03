from flask import Blueprint
from flask_jwt_extended import get_jwt_identity
from werkzeug.wrappers import Response

from app.services.admin_service import AdminService
from app.utils.auth import role_required
from app.utils.responses import success_response
from app.utils.validation import parse_json_object

admin_blueprint = Blueprint("admin", __name__)
admin_service = AdminService()


def _identity() -> int:
    return int(get_jwt_identity())


@admin_blueprint.get("/admin/dashboard")
@role_required("admin")
def admin_dashboard() -> tuple[Response, int]:
    return success_response({"dashboard": admin_service.get_dashboard()})


@admin_blueprint.get("/admin/doctors")
@role_required("admin")
def list_doctors() -> tuple[Response, int]:
    return success_response({"doctors": admin_service.list_doctors()})


@admin_blueprint.patch("/admin/doctors/<int:doctor_id>/verification")
@role_required("admin")
def set_doctor_verification(doctor_id: int) -> tuple[Response, int]:
    doctor = admin_service.set_doctor_verification(
        doctor_id=doctor_id,
        admin_id=_identity(),
        payload=parse_json_object(),
    )
    return success_response({"doctor": doctor})
