from flask import Blueprint
from flask_jwt_extended import get_jwt_identity
from werkzeug.wrappers import Response

from app.services.doctor_dashboard_service import DoctorDashboardService
from app.utils.auth import role_required
from app.utils.responses import success_response

doctor_dashboard_blueprint = Blueprint("doctor_dashboard", __name__)
doctor_dashboard_service = DoctorDashboardService()


def _identity() -> int:
    return int(get_jwt_identity())


@doctor_dashboard_blueprint.get("/doctors/me/dashboard")
@role_required("doctor", require_verified_doctor=True)
def doctor_dashboard() -> tuple[Response, int]:
    return success_response(
        {"dashboard": doctor_dashboard_service.get_dashboard(_identity())}
    )


@doctor_dashboard_blueprint.get(
    "/doctors/me/appointments/<int:appointment_id>/patient-history"
)
@role_required("doctor", require_verified_doctor=True)
def patient_history(appointment_id: int) -> tuple[Response, int]:
    history = doctor_dashboard_service.get_patient_history(
        doctor_id=_identity(),
        appointment_id=appointment_id,
    )
    return success_response({"history": history})
