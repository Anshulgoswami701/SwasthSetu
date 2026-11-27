from flask import Blueprint
from flask_jwt_extended import get_jwt_identity
from werkzeug.wrappers import Response

from app.services.patient_service import PatientService
from app.utils.auth import role_required
from app.utils.responses import success_response
from app.utils.validation import parse_json_object

patients_blueprint = Blueprint("patients", __name__)
patient_service = PatientService()


def _patient_id() -> int:
    return int(get_jwt_identity())


@patients_blueprint.get("/patients/me/profile")
@role_required("patient")
def get_profile() -> tuple[Response, int]:
    profile = patient_service.get_profile(_patient_id())
    return success_response({"profile": profile.to_dict() if profile else None})


@patients_blueprint.patch("/patients/me/profile")
@role_required("patient")
def update_profile() -> tuple[Response, int]:
    payload = parse_json_object()
    profile = patient_service.update_profile(_patient_id(), payload)
    return success_response({"profile": profile.to_dict()})


@patients_blueprint.post("/patients/me/family-members")
@role_required("patient")
def create_family_member() -> tuple[Response, int]:
    payload = parse_json_object(required_fields=("name", "relationship"))
    member = patient_service.create_family_member(_patient_id(), payload)
    return success_response({"family_member": member.to_dict()}, status_code=201)


@patients_blueprint.get("/patients/me/family-members")
@role_required("patient")
def list_family_members() -> tuple[Response, int]:
    members = patient_service.list_family_members(_patient_id())
    return success_response(
        {"family_members": [member.to_dict() for member in members]}
    )


@patients_blueprint.get("/patients/me/family-members/<int:member_id>")
@role_required("patient")
def get_family_member(member_id: int) -> tuple[Response, int]:
    member = patient_service.get_family_member(_patient_id(), member_id)
    return success_response({"family_member": member.to_dict()})


@patients_blueprint.patch("/patients/me/family-members/<int:member_id>")
@role_required("patient")
def update_family_member(member_id: int) -> tuple[Response, int]:
    payload = parse_json_object()
    member = patient_service.update_family_member(_patient_id(), member_id, payload)
    return success_response({"family_member": member.to_dict()})


@patients_blueprint.delete("/patients/me/family-members/<int:member_id>")
@role_required("patient")
def delete_family_member(member_id: int) -> tuple[Response, int]:
    patient_service.delete_family_member(_patient_id(), member_id)
    return success_response({"deleted": True})
