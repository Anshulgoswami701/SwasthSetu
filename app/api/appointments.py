from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity
from werkzeug.wrappers import Response

from app.services.appointment_service import AppointmentService
from app.utils.auth import role_required
from app.utils.errors import ApiError
from app.utils.responses import success_response
from app.utils.validation import parse_json_object

appointments_blueprint = Blueprint("appointments", __name__)
appointment_service = AppointmentService()


def _identity() -> int:
    return int(get_jwt_identity())


@appointments_blueprint.get("/doctors")
@role_required("patient")
def list_verified_doctors() -> tuple[Response, int]:
    return success_response(
        {"doctors": appointment_service.list_verified_doctors()}
    )


@appointments_blueprint.post("/appointments/doctor/availability")
@role_required("doctor", require_verified_doctor=True)
def set_availability() -> tuple[Response, int]:
    payload = parse_json_object()
    slots = appointment_service.set_availability(
        doctor_id=_identity(),
        payload=payload,
    )
    return success_response(
        {"slots": [slot.to_dict() for slot in slots]},
        status_code=201,
    )


@appointments_blueprint.get("/appointments/slots")
@role_required("patient", "doctor", "admin")
def list_slots() -> tuple[Response, int]:
    doctor_id = request.args.get("doctor_id", type=int)
    target_date = request.args.get("date")
    if doctor_id is None or target_date is None:
        raise ApiError(
            code="missing_required_fields",
            message="One or more required fields are missing.",
            status_code=400,
            details={"fields": ["doctor_id", "date"]},
        )
    try:
        from datetime import date

        parsed_date = date.fromisoformat(target_date)
    except ValueError:
        raise ApiError(
            code="validation_error",
            message="Date must use YYYY-MM-DD format.",
            status_code=400,
        ) from None
    slots = appointment_service.list_slots(
        doctor_id=doctor_id,
        target_date=parsed_date,
    )
    return success_response({"slots": [slot.to_dict() for slot in slots]})


@appointments_blueprint.post("/appointments")
@role_required("patient")
def book_appointment() -> tuple[Response, int]:
    payload = parse_json_object(required_fields=("slot_id",))
    slot_id = payload["slot_id"]
    if isinstance(slot_id, bool) or not isinstance(slot_id, int):
        raise ApiError(
            code="validation_error",
            message="slot_id must be an integer.",
            status_code=400,
        )
    appointment = appointment_service.book(
        patient_id=_identity(),
        slot_id=slot_id,
    )
    return success_response(
        {"appointment": appointment.to_dict()},
        status_code=201,
    )


@appointments_blueprint.get("/appointments/me")
@role_required("patient")
def list_my_appointments() -> tuple[Response, int]:
    appointments = appointment_service.list_patient_appointments(_identity())
    return success_response(
        {"appointments": [appointment.to_dict() for appointment in appointments]}
    )


@appointments_blueprint.post("/appointments/<int:appointment_id>/cancel")
@role_required("patient")
def cancel_appointment(appointment_id: int) -> tuple[Response, int]:
    appointment = appointment_service.cancel(
        patient_id=_identity(),
        appointment_id=appointment_id,
    )
    return success_response({"appointment": appointment.to_dict()})


@appointments_blueprint.post("/appointments/<int:appointment_id>/reschedule")
@role_required("patient")
def reschedule_appointment(appointment_id: int) -> tuple[Response, int]:
    payload = parse_json_object(required_fields=("slot_id",))
    slot_id = payload["slot_id"]
    if isinstance(slot_id, bool) or not isinstance(slot_id, int):
        raise ApiError(
            code="validation_error",
            message="slot_id must be an integer.",
            status_code=400,
        )
    appointment = appointment_service.reschedule(
        patient_id=_identity(),
        appointment_id=appointment_id,
        new_slot_id=slot_id,
    )
    return success_response({"appointment": appointment.to_dict()})
