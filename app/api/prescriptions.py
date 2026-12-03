from flask import Blueprint
from flask_jwt_extended import get_jwt_identity
from werkzeug.wrappers import Response

from app.services.prescription_service import PrescriptionService
from app.utils.auth import role_required
from app.utils.responses import success_response
from app.utils.validation import parse_json_object

prescriptions_blueprint = Blueprint("prescriptions", __name__)
prescription_service = PrescriptionService()


def _identity() -> int:
    return int(get_jwt_identity())


@prescriptions_blueprint.post(
    "/patients/me/reports/<int:report_id>/prescription-extraction"
)
@role_required("patient")
def extract_prescription(report_id: int) -> tuple[Response, int]:
    draft = prescription_service.extract_from_report(
        patient_id=_identity(),
        report_id=report_id,
    )
    return success_response(
        {"prescription": prescription_service.serialize_draft(draft)},
        status_code=201,
    )


@prescriptions_blueprint.get(
    "/patients/me/reports/<int:report_id>/prescription-extraction"
)
@role_required("patient")
def get_prescription_extraction(report_id: int) -> tuple[Response, int]:
    draft = prescription_service.get_extracted_draft(
        patient_id=_identity(),
        report_id=report_id,
    )
    return success_response(
        {"prescription": prescription_service.serialize_draft(draft)}
    )


@prescriptions_blueprint.patch(
    "/patients/me/prescription-drafts/<int:draft_id>"
)
@role_required("patient")
def update_prescription_draft(draft_id: int) -> tuple[Response, int]:
    draft = prescription_service.update_extracted_draft(
        patient_id=_identity(),
        draft_id=draft_id,
        payload=parse_json_object(),
    )
    return success_response(
        {"prescription": prescription_service.serialize_draft(draft)}
    )


@prescriptions_blueprint.post(
    "/doctors/me/appointments/<int:appointment_id>/prescriptions"
)
@role_required("doctor", require_verified_doctor=True)
def create_electronic_prescription(
    appointment_id: int,
) -> tuple[Response, int]:
    prescription = prescription_service.create_electronic_prescription(
        doctor_id=_identity(),
        appointment_id=appointment_id,
        payload=parse_json_object(),
    )
    return success_response(
        {
            "prescription": prescription_service.serialize_electronic_prescription(
                prescription
            )
        },
        status_code=201,
    )


@prescriptions_blueprint.get("/doctors/me/prescriptions")
@role_required("doctor", require_verified_doctor=True)
def list_doctor_prescriptions() -> tuple[Response, int]:
    prescriptions = prescription_service.list_doctor_prescriptions(_identity())
    return success_response(
        {
            "prescriptions": [
                prescription_service.serialize_electronic_prescription(prescription)
                for prescription in prescriptions
            ]
        }
    )


@prescriptions_blueprint.get(
    "/doctors/me/prescriptions/<int:prescription_id>"
)
@role_required("doctor", require_verified_doctor=True)
def get_doctor_prescription(prescription_id: int) -> tuple[Response, int]:
    prescription = prescription_service.get_doctor_prescription(
        doctor_id=_identity(),
        prescription_id=prescription_id,
    )
    return success_response(
        {
            "prescription": prescription_service.serialize_electronic_prescription(
                prescription
            )
        }
    )


@prescriptions_blueprint.get("/patients/me/prescriptions")
@role_required("patient")
def list_patient_prescriptions() -> tuple[Response, int]:
    prescriptions = prescription_service.list_patient_prescriptions(_identity())
    return success_response(
        {
            "prescriptions": [
                prescription_service.serialize_electronic_prescription(prescription)
                for prescription in prescriptions
            ]
        }
    )


@prescriptions_blueprint.get("/patients/me/prescription-drafts")
@role_required("patient")
def list_patient_prescription_drafts() -> tuple[Response, int]:
    return success_response(
        {"prescription_drafts": prescription_service.list_patient_drafts(_identity())}
    )


@prescriptions_blueprint.get(
    "/patients/me/prescriptions/<int:prescription_id>"
)
@role_required("patient")
def get_patient_prescription(prescription_id: int) -> tuple[Response, int]:
    prescription = prescription_service.get_patient_prescription(
        patient_id=_identity(),
        prescription_id=prescription_id,
    )
    return success_response(
        {
            "prescription": prescription_service.serialize_electronic_prescription(
                prescription
            )
        }
    )
