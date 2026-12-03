from flask import Blueprint, request, send_file
from flask_jwt_extended import get_jwt_identity
from werkzeug.wrappers import Response

from app.services.health_service import HealthService
from app.services.lab_analysis_service import LabAnalysisService
from app.utils.auth import role_required
from app.utils.errors import ApiError
from app.utils.responses import success_response
from app.utils.validation import parse_json_object

health_records_blueprint = Blueprint("health_records", __name__)
health_service = HealthService()
lab_analysis_service = LabAnalysisService()


def _patient_id() -> int:
    return int(get_jwt_identity())


def _subject_filter() -> tuple[int | None, bool]:
    if "subject_member_id" not in request.args:
        return None, False

    raw_member_id = request.args["subject_member_id"]
    if not raw_member_id:
        return None, True
    try:
        return int(raw_member_id), True
    except ValueError:
        raise ApiError(
            code="validation_error",
            message="One or more fields are invalid.",
            status_code=400,
            details={
                "fields": {
                    "subject_member_id": "subject_member_id must be an integer."
                }
            },
        ) from None


@health_records_blueprint.post("/patients/me/reports")
@role_required("patient")
def upload_report() -> tuple[Response, int]:
    if "file" not in request.files:
        raise ApiError(
            code="missing_required_fields",
            message="One or more required fields are missing.",
            status_code=400,
            details={"fields": ["file"]},
        )
    report = health_service.upload_report(
        user_id=_patient_id(),
        file=request.files["file"],
        fields=request.form.to_dict(),
    )
    return success_response({"report": report.to_dict()}, status_code=201)


@health_records_blueprint.get("/patients/me/reports")
@role_required("patient")
def list_reports() -> tuple[Response, int]:
    subject_member_id, filter_subject = _subject_filter()
    reports = health_service.list_reports(
        user_id=_patient_id(),
        subject_member_id=subject_member_id,
        filter_subject=filter_subject,
    )
    return success_response(
        {"reports": [report.to_dict() for report in reports]}
    )


@health_records_blueprint.get("/patients/me/reports/<int:report_id>")
@role_required("patient")
def get_report(report_id: int) -> tuple[Response, int]:
    report = health_service.get_report(
        user_id=_patient_id(),
        report_id=report_id,
    )
    return success_response({"report": report.to_dict()})


@health_records_blueprint.get("/patients/me/reports/<int:report_id>/download")
@role_required("patient")
def download_report(report_id: int):
    report, path = health_service.get_stored_report_path(
        user_id=_patient_id(),
        report_id=report_id,
    )
    return send_file(
        path,
        mimetype=report.mime_type,
        as_attachment=True,
        download_name=report.original_filename,
    )


@health_records_blueprint.delete("/patients/me/reports/<int:report_id>")
@role_required("patient")
def delete_report(report_id: int) -> tuple[Response, int]:
    health_service.delete_report(
        user_id=_patient_id(),
        report_id=report_id,
    )
    return success_response({"deleted": True})


@health_records_blueprint.post("/patients/me/vitals")
@role_required("patient")
def create_vital() -> tuple[Response, int]:
    payload = parse_json_object()
    vital = health_service.create_vital(
        user_id=_patient_id(),
        payload=payload,
    )
    return success_response({"vital": vital.to_dict()}, status_code=201)


@health_records_blueprint.get("/patients/me/vitals")
@role_required("patient")
def list_vitals() -> tuple[Response, int]:
    subject_member_id, filter_subject = _subject_filter()
    vital_type = request.args.get("vital_type")
    vitals = health_service.list_vitals(
        user_id=_patient_id(),
        subject_member_id=subject_member_id,
        vital_type=vital_type,
        filter_subject=filter_subject,
    )
    return success_response({"vitals": [vital.to_dict() for vital in vitals]})


@health_records_blueprint.get("/patients/me/timeline")
@role_required("patient")
def timeline() -> tuple[Response, int]:
    subject_member_id, filter_subject = _subject_filter()
    items = health_service.get_timeline(
        user_id=_patient_id(),
        subject_member_id=subject_member_id,
        filter_subject=filter_subject,
    )
    return success_response({"timeline": items})


@health_records_blueprint.post("/patients/me/reports/<int:report_id>/analysis")
@role_required("patient")
def analyze_report(report_id: int) -> tuple[Response, int]:
    analysis = lab_analysis_service.analyze_report(
        user_id=_patient_id(),
        report_id=report_id,
    )
    return success_response(
        {"analysis": lab_analysis_service.serialize_analysis(analysis)},
        status_code=201,
    )


@health_records_blueprint.get("/patients/me/reports/<int:report_id>/analysis")
@role_required("patient")
def get_report_analysis(report_id: int) -> tuple[Response, int]:
    analysis = lab_analysis_service.get_analysis(
        user_id=_patient_id(),
        report_id=report_id,
    )
    return success_response(
        {"analysis": lab_analysis_service.serialize_analysis(analysis)}
    )
