import math
import uuid
from datetime import date, datetime
from pathlib import Path
from typing import Any

from flask import current_app
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from app.models.health import HealthReport, VitalRecord
from app.repositories.health_repository import HealthRepository
from app.utils.errors import ApiError


ALLOWED_REPORT_TYPES = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
}
MAX_REPORT_SIZE = 10 * 1024 * 1024
VITAL_LIMITS = {
    "blood_pressure_systolic": (50.0, 300.0),
    "blood_pressure_diastolic": (30.0, 200.0),
    "heart_rate": (30.0, 250.0),
    "glucose": (20.0, 600.0),
    "temperature": (30.0, 45.0),
    "weight": (1.0, 500.0),
    "oxygen_saturation": (50.0, 100.0),
}


class HealthService:
    def __init__(self, repository: HealthRepository | None = None) -> None:
        self._repository = repository or HealthRepository()

    def upload_report(
        self,
        *,
        user_id: int,
        file: FileStorage,
        fields: dict[str, Any],
    ) -> HealthReport:
        title = self._required_string(fields, "title", 150)
        report_type = self._required_string(fields, "report_type", 50)
        report_date = self._parse_date(fields.get("report_date"), "report_date")
        subject_member_id = self._parse_subject_member_id(
            fields.get("subject_member_id"),
            user_id,
        )

        original_filename = secure_filename(file.filename or "")
        if not original_filename:
            raise self._validation_error("file", "A file name is required.")
        if file.mimetype not in ALLOWED_REPORT_TYPES:
            raise self._validation_error(
                "file",
                "Only PDF, JPEG, and PNG files are allowed.",
            )
        file.stream.seek(0, 2)
        file_size = file.stream.tell()
        file.stream.seek(0)
        if file_size <= 0:
            raise self._validation_error("file", "The file is empty.")
        if file_size > MAX_REPORT_SIZE:
            raise self._validation_error("file", "The file exceeds 10 MB.")

        upload_folder = Path(current_app.config["UPLOAD_FOLDER"])
        upload_folder.mkdir(parents=True, exist_ok=True)
        stored_filename = f"{uuid.uuid4().hex}{ALLOWED_REPORT_TYPES[file.mimetype]}"
        destination = upload_folder / stored_filename
        file.save(destination)

        report = HealthReport(
            user_id=user_id,
            subject_member_id=subject_member_id,
            title=title,
            report_type=report_type,
            report_date=report_date,
            original_filename=original_filename,
            stored_filename=stored_filename,
            mime_type=file.mimetype,
            file_size=file_size,
        )
        try:
            return self._repository.create_report(report)
        except Exception:
            destination.unlink(missing_ok=True)
            raise

    def list_reports(
        self,
        *,
        user_id: int,
        subject_member_id: int | None,
        filter_subject: bool = False,
    ) -> list[HealthReport]:
        if subject_member_id is not None:
            self._validate_owned_subject(user_id, subject_member_id)
        return self._repository.list_reports(
            user_id=user_id,
            subject_member_id=subject_member_id,
            filter_subject=filter_subject,
        )

    def get_report(self, *, user_id: int, report_id: int) -> HealthReport:
        report = self._repository.get_report(user_id=user_id, report_id=report_id)
        if report is None:
            raise self._not_found_error("health_report")
        return report

    def delete_report(self, *, user_id: int, report_id: int) -> None:
        report = self.get_report(user_id=user_id, report_id=report_id)
        if self._repository.report_has_related_records(report_id=report.id):
            raise ApiError(
                code="health_report_has_related_records",
                message=(
                    "This report is linked to analysis or prescription records "
                    "and cannot be deleted."
                ),
                status_code=409,
            )
        self._repository.delete_report(report)
        upload_folder = Path(current_app.config["UPLOAD_FOLDER"])
        (upload_folder / report.stored_filename).unlink(missing_ok=True)

    def create_vital(
        self,
        *,
        user_id: int,
        payload: dict[str, Any],
    ) -> VitalRecord:
        unexpected = set(payload) - {
            "subject_member_id",
            "vital_type",
            "value",
            "unit",
            "measured_at",
            "note",
        }
        if unexpected:
            raise self._unexpected_fields_error(unexpected)
        missing = [
            field
            for field in ("vital_type", "value", "unit", "measured_at")
            if field not in payload
        ]
        if missing:
            raise ApiError(
                code="missing_required_fields",
                message="One or more required fields are missing.",
                status_code=400,
                details={"fields": missing},
            )

        vital_type = self._required_string(payload, "vital_type", 50)
        if vital_type not in VITAL_LIMITS:
            raise self._validation_error(
                "vital_type",
                "Unsupported vital type.",
            )
        value = payload["value"]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise self._validation_error("value", "Value must be a number.")
        value = float(value)
        if not math.isfinite(value):
            raise self._validation_error("value", "Value must be finite.")
        minimum, maximum = VITAL_LIMITS[vital_type]
        if value < minimum or value > maximum:
            raise self._validation_error(
                "value",
                f"Value must be between {minimum:g} and {maximum:g}.",
            )
        unit = self._required_string(payload, "unit", 30)
        measured_at = self._parse_datetime(payload["measured_at"])
        subject_member_id = self._parse_subject_member_id(
            payload.get("subject_member_id"),
            user_id,
        )
        note = payload.get("note")
        if note is not None:
            if not isinstance(note, str) or len(note.strip()) > 500:
                raise self._validation_error(
                    "note",
                    "Note must be 500 characters or fewer.",
                )
            note = note.strip() or None

        vital = VitalRecord(
            user_id=user_id,
            subject_member_id=subject_member_id,
            vital_type=vital_type,
            value=value,
            unit=unit,
            measured_at=measured_at,
            note=note,
        )
        return self._repository.create_vital(vital)

    def list_vitals(
        self,
        *,
        user_id: int,
        subject_member_id: int | None,
        vital_type: str | None,
        filter_subject: bool = False,
    ) -> list[VitalRecord]:
        if subject_member_id is not None:
            self._validate_owned_subject(user_id, subject_member_id)
        return self._repository.list_vitals(
            user_id=user_id,
            subject_member_id=subject_member_id,
            vital_type=vital_type,
            filter_subject=filter_subject,
        )

    def get_timeline(
        self,
        *,
        user_id: int,
        subject_member_id: int | None,
        filter_subject: bool = False,
    ) -> list[dict[str, Any]]:
        if subject_member_id is not None:
            self._validate_owned_subject(user_id, subject_member_id)
        reports = self._repository.list_reports(
            user_id=user_id,
            subject_member_id=subject_member_id,
            filter_subject=filter_subject,
        )
        vitals = self._repository.list_vitals(
            user_id=user_id,
            subject_member_id=subject_member_id,
            vital_type=None,
            filter_subject=filter_subject,
        )
        timeline = [
            {
                "kind": "report",
                "recorded_at": f"{report.report_date.isoformat()}T00:00:00",
                "record": report.to_dict(),
            }
            for report in reports
        ]
        timeline.extend(
            {
                "kind": "vital",
                "recorded_at": vital.measured_at.isoformat(),
                "record": vital.to_dict(),
            }
            for vital in vitals
        )
        return sorted(
            timeline,
            key=lambda item: item["recorded_at"],
            reverse=True,
        )

    def get_stored_report_path(self, *, user_id: int, report_id: int) -> tuple[HealthReport, Path]:
        report = self.get_report(user_id=user_id, report_id=report_id)
        path = Path(current_app.config["UPLOAD_FOLDER"]) / report.stored_filename
        if not path.is_file():
            raise self._not_found_error("stored_report")
        return report, path

    def _validate_owned_subject(self, user_id: int, member_id: int) -> None:
        if self._repository.get_owned_family_member(
            user_id=user_id,
            member_id=member_id,
        ) is None:
            raise self._not_found_error("family_member")

    def _parse_subject_member_id(
        self,
        value: Any,
        user_id: int,
    ) -> int | None:
        if value in (None, ""):
            return None
        if isinstance(value, bool):
            raise self._validation_error(
                "subject_member_id",
                "subject_member_id must be an integer.",
            )
        try:
            member_id = int(value)
        except (TypeError, ValueError):
            raise self._validation_error(
                "subject_member_id",
                "subject_member_id must be an integer.",
            ) from None
        self._validate_owned_subject(user_id, member_id)
        return member_id

    @staticmethod
    def _required_string(fields: dict[str, Any], field: str, maximum: int) -> str:
        value = fields.get(field)
        if not isinstance(value, str) or not value.strip():
            raise HealthService._validation_error_static(
                field,
                f"{field} is required.",
            )
        value = value.strip()
        if len(value) > maximum:
            raise HealthService._validation_error_static(
                field,
                f"{field} must be {maximum} characters or fewer.",
            )
        return value

    @staticmethod
    def _parse_date(value: Any, field: str) -> date:
        if not isinstance(value, str):
            raise HealthService._validation_error_static(
                field,
                f"{field} must use YYYY-MM-DD format.",
            )
        try:
            parsed = date.fromisoformat(value)
        except ValueError:
            raise HealthService._validation_error_static(
                field,
                f"{field} must use YYYY-MM-DD format.",
            ) from None
        if parsed > date.today():
            raise HealthService._validation_error_static(
                field,
                f"{field} cannot be in the future.",
            )
        return parsed

    @staticmethod
    def _parse_datetime(value: Any) -> datetime:
        if not isinstance(value, str):
            raise HealthService._validation_error_static(
                "measured_at",
                "measured_at must use ISO 8601 format.",
            )
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError:
            raise HealthService._validation_error_static(
                "measured_at",
                "measured_at must use ISO 8601 format.",
            ) from None
        now = datetime.now(parsed.tzinfo) if parsed.tzinfo else datetime.now()
        if parsed > now:
            raise HealthService._validation_error_static(
                "measured_at",
                "measured_at cannot be in the future.",
            )
        return parsed

    @staticmethod
    def _validation_error(field: str, message: str) -> ApiError:
        return HealthService._validation_error_static(field, message)

    @staticmethod
    def _validation_error_static(field: str, message: str) -> ApiError:
        return ApiError(
            code="validation_error",
            message="One or more fields are invalid.",
            status_code=400,
            details={"fields": {field: message}},
        )

    @staticmethod
    def _unexpected_fields_error(fields: set[str]) -> ApiError:
        return ApiError(
            code="unexpected_fields",
            message="The request contains unsupported fields.",
            status_code=400,
            details={"fields": sorted(fields)},
        )

    @staticmethod
    def _not_found_error(resource: str) -> ApiError:
        return ApiError(
            code=f"{resource}_not_found",
            message=f"The {resource.replace('_', ' ')} was not found.",
            status_code=404,
        )
