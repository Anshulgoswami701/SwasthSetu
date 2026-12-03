import base64
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Protocol

from flask import current_app

from app.models.health import (
    ElectronicPrescription,
    ElectronicPrescriptionItem,
    HealthReport,
    PrescriptionDraftItem,
    PrescriptionRecord,
)
from app.repositories.health_repository import HealthRepository
from app.repositories.prescription_repository import (
    PrescriptionOwner,
    PrescriptionRepository,
)
from app.utils.errors import ApiError


class PrescriptionExtractionProvider(Protocol):
    def extract(self, *, mime_type: str, content: bytes) -> str: ...


class GeminiPrescriptionExtractionProvider:
    def extract(self, *, mime_type: str, content: bytes) -> str:
        api_key = str(current_app.config.get("GEMINI_API_KEY", "")).strip()
        if not api_key:
            raise ApiError(
                code="prescription_provider_unconfigured",
                message="Prescription extraction is unavailable because the provider is not configured.",
                status_code=503,
            )

        model = str(current_app.config.get("GEMINI_MODEL", "gemini-2.5-flash"))
        prompt = (
            "Read the prescription image and transcribe only medicines, doses, "
            "and frequencies that are clearly visible. Do not diagnose, recommend, "
            "correct, or infer any medication or instruction. If any required "
            "field is missing or unreadable, return an empty string for that field. "
            "Return JSON only with exactly this shape: "
            '{"medicines":[{"medicine":"...","dose":"...","frequency":"..."}]}.'
        )
        body = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {
                            "inline_data": {
                                "mime_type": mime_type,
                                "data": base64.b64encode(content).decode("ascii"),
                            }
                        },
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0,
            },
        }
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{urllib.parse.quote(model, safe='')}:generateContent"
            f"?key={urllib.parse.quote(api_key, safe='')}"
        )
        request = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (
            urllib.error.URLError,
            TimeoutError,
            json.JSONDecodeError,
            UnicodeDecodeError,
        ) as error:
            raise ApiError(
                code="prescription_provider_error",
                message="Prescription extraction provider is unavailable. Try again later.",
                status_code=502,
            ) from error

        try:
            return payload["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError) as error:
            raise ApiError(
                code="prescription_provider_error",
                message="Prescription extraction provider returned an unreadable response.",
                status_code=502,
            ) from error


class PrescriptionService:
    def __init__(
        self,
        *,
        health_repository: HealthRepository | None = None,
        repository: PrescriptionRepository | None = None,
        provider: PrescriptionExtractionProvider | None = None,
    ) -> None:
        self._health_repository = health_repository or HealthRepository()
        self._repository = repository or PrescriptionRepository()
        self._provider = provider or GeminiPrescriptionExtractionProvider()

    def extract_from_report(
        self,
        *,
        patient_id: int,
        report_id: int,
    ) -> PrescriptionRecord:
        report = self._get_owned_report(patient_id=patient_id, report_id=report_id)
        if report.report_type.strip().lower() != "prescription":
            raise self._validation_error(
                "report_id",
                "Only reports of type 'prescription' can be digitized.",
            )
        if report.mime_type not in {"image/jpeg", "image/png"}:
            raise self._validation_error(
                "report_id",
                "Prescription digitization accepts JPEG or PNG images.",
            )

        existing = self._repository.get_extracted_draft_for_report(
            user_id=patient_id,
            report_id=report.id,
        )
        if existing is not None:
            return existing

        path = self._report_path(report)
        if not path.is_file():
            raise ApiError(
                code="stored_report_not_found",
                message="The stored prescription image was not found.",
                status_code=404,
            )
        try:
            content = path.read_bytes()
        except OSError as error:
            raise ApiError(
                code="prescription_source_unavailable",
                message="The prescription image could not be read.",
                status_code=500,
            ) from error

        raw_output = self._provider.extract(
            mime_type=report.mime_type,
            content=content,
        )
        medicines = self._validate_extraction_output(raw_output)
        draft = PrescriptionRecord(
            user_id=patient_id,
            subject_member_id=report.subject_member_id,
            title=report.title,
            prescription_date=report.report_date,
            source_report_id=report.id,
            status="extracted_draft",
        )
        items = [
            PrescriptionDraftItem(
                medicine=item["medicine"],
                dose=item["dose"],
                frequency=item["frequency"],
            )
            for item in medicines
        ]
        return self._repository.create_extracted_draft(draft=draft, items=items)

    def get_extracted_draft(
        self,
        *,
        patient_id: int,
        report_id: int,
    ) -> PrescriptionRecord:
        self._get_owned_report(patient_id=patient_id, report_id=report_id)
        draft = self._repository.get_extracted_draft_for_report(
            user_id=patient_id,
            report_id=report_id,
        )
        if draft is None:
            raise self._not_found_error("prescription_draft")
        return draft

    def update_extracted_draft(
        self,
        *,
        patient_id: int,
        draft_id: int,
        payload: dict[str, Any],
    ) -> PrescriptionRecord:
        unexpected = set(payload) - {"medicines"}
        if unexpected:
            raise ApiError(
                code="unexpected_fields",
                message="The request contains unsupported fields.",
                status_code=400,
                details={"fields": sorted(unexpected)},
            )
        if "medicines" not in payload:
            raise ApiError(
                code="missing_required_fields",
                message="One or more required fields are missing.",
                status_code=400,
                details={"fields": ["medicines"]},
            )
        draft = self._repository.get_owned_draft(
            user_id=patient_id,
            draft_id=draft_id,
        )
        if draft is None:
            raise self._not_found_error("prescription_draft")
        medicines = self._normalize_medicines(
            payload["medicines"],
            error_code="validation_error",
            status_code=400,
        )
        items = [
            PrescriptionDraftItem(
                prescription_record_id=draft.id,
                medicine=item["medicine"],
                dose=item["dose"],
                frequency=item["frequency"],
            )
            for item in medicines
        ]
        self._repository.replace_draft_items(draft_id=draft.id, items=items)
        return draft

    def create_electronic_prescription(
        self,
        *,
        doctor_id: int,
        appointment_id: int,
        payload: dict[str, Any],
    ) -> ElectronicPrescription:
        unexpected = set(payload) - {"medicines", "source_draft_id"}
        if unexpected:
            raise ApiError(
                code="unexpected_fields",
                message="The request contains unsupported fields.",
                status_code=400,
                details={"fields": sorted(unexpected)},
            )
        if "medicines" not in payload:
            raise ApiError(
                code="missing_required_fields",
                message="One or more required fields are missing.",
                status_code=400,
                details={"fields": ["medicines"]},
            )

        appointment = self._repository.get_appointment(appointment_id)
        if appointment is None or appointment.doctor_id != doctor_id:
            raise self._not_found_error("appointment")
        if appointment.status != "booked":
            raise ApiError(
                code="appointment_not_active",
                message="A prescription can only be issued for a booked appointment.",
                status_code=409,
            )

        medicines = self._normalize_medicines(
            payload["medicines"],
            error_code="validation_error",
            status_code=400,
        )
        source_draft_id = self._parse_optional_id(
            payload.get("source_draft_id"),
            field="source_draft_id",
        )
        if source_draft_id is not None:
            source_draft = self._repository.get_owned_draft(
                user_id=appointment.patient_id,
                draft_id=source_draft_id,
            )
            if source_draft is None:
                raise self._not_found_error("prescription_draft")

        prescription = ElectronicPrescription(
            appointment_id=appointment.id,
            doctor_id=doctor_id,
            patient_id=appointment.patient_id,
            source_record_id=source_draft_id,
            status="issued",
        )
        items = [
            ElectronicPrescriptionItem(
                medicine=item["medicine"],
                dose=item["dose"],
                frequency=item["frequency"],
            )
            for item in medicines
        ]
        return self._repository.create_electronic_prescription(
            prescription=prescription,
            items=items,
        )

    def list_patient_prescriptions(
        self,
        patient_id: int,
    ) -> list[ElectronicPrescription]:
        return self._repository.list_electronic_prescriptions(
            owner_field="patient_id",
            owner_id=patient_id,
        )

    def list_patient_drafts(self, patient_id: int) -> list[dict[str, Any]]:
        return [
            self.serialize_draft(draft)
            for draft in self._repository.list_extracted_drafts(patient_id)
        ]

    def list_doctor_prescriptions(
        self,
        doctor_id: int,
    ) -> list[ElectronicPrescription]:
        return self._repository.list_electronic_prescriptions(
            owner_field="doctor_id",
            owner_id=doctor_id,
        )

    def get_patient_prescription(
        self,
        *,
        patient_id: int,
        prescription_id: int,
    ) -> ElectronicPrescription:
        return self._get_electronic_prescription(
            owner_field="patient_id",
            owner_id=patient_id,
            prescription_id=prescription_id,
        )

    def get_doctor_prescription(
        self,
        *,
        doctor_id: int,
        prescription_id: int,
    ) -> ElectronicPrescription:
        return self._get_electronic_prescription(
            owner_field="doctor_id",
            owner_id=doctor_id,
            prescription_id=prescription_id,
        )

    def serialize_draft(self, draft: PrescriptionRecord) -> dict[str, Any]:
        data = draft.to_dict()
        data.update(
            {
                "prescription_type": "extracted_draft",
                "doctor_issued": False,
                "requires_review": True,
                "medicines": [
                    item.to_dict()
                    for item in self._repository.get_draft_items(draft.id)
                ],
            }
        )
        return data

    def serialize_electronic_prescription(
        self,
        prescription: ElectronicPrescription,
    ) -> dict[str, Any]:
        return {
            "id": prescription.id,
            "appointment_id": prescription.appointment_id,
            "doctor_id": prescription.doctor_id,
            "patient_id": prescription.patient_id,
            "source_draft_id": prescription.source_record_id,
            "status": prescription.status,
            "prescription_type": "doctor_issued",
            "doctor_issued": True,
            "requires_review": False,
            "issued_at": prescription.issued_at.isoformat(),
            "medicines": [
                item.to_dict()
                for item in self._repository.get_electronic_prescription_items(
                    prescription.id
                )
            ],
        }

    def _get_electronic_prescription(
        self,
        *,
        owner_field: PrescriptionOwner,
        owner_id: int,
        prescription_id: int,
    ) -> ElectronicPrescription:
        prescription = self._repository.get_electronic_prescription(
            prescription_id=prescription_id,
            owner_field=owner_field,
            owner_id=owner_id,
        )
        if prescription is None:
            raise self._not_found_error("electronic_prescription")
        return prescription

    def _get_owned_report(self, *, patient_id: int, report_id: int) -> HealthReport:
        report = self._health_repository.get_report(
            user_id=patient_id,
            report_id=report_id,
        )
        if report is None:
            raise self._not_found_error("health_report")
        return report

    @staticmethod
    def _report_path(report: HealthReport) -> Path:
        return Path(current_app.config["UPLOAD_FOLDER"]) / report.stored_filename

    @classmethod
    def _validate_extraction_output(cls, raw_output: str) -> list[dict[str, str]]:
        try:
            data = json.loads(raw_output)
        except json.JSONDecodeError as error:
            raise ApiError(
                code="invalid_prescription_output",
                message="Prescription extraction returned invalid JSON.",
                status_code=502,
            ) from error
        if not isinstance(data, dict) or set(data) != {"medicines"}:
            raise cls._invalid_extraction_error()
        return cls._normalize_medicines(
            data["medicines"],
            error_code="invalid_prescription_output",
            status_code=502,
        )

    @staticmethod
    def _normalize_medicines(
        value: Any,
        *,
        error_code: str,
        status_code: int,
    ) -> list[dict[str, str]]:
        def invalid() -> ApiError:
            return ApiError(
                code=error_code,
                message="Medicine, dose, and frequency must be provided for every item.",
                status_code=status_code,
            )

        if not isinstance(value, list) or not value or len(value) > 50:
            raise invalid()

        medicines: list[dict[str, str]] = []
        for item in value:
            if not isinstance(item, dict) or set(item) != {
                "medicine",
                "dose",
                "frequency",
            }:
                raise invalid()
            normalized: dict[str, str] = {}
            for field, maximum in (
                ("medicine", 150),
                ("dose", 100),
                ("frequency", 100),
            ):
                field_value = item[field]
                if (
                    not isinstance(field_value, str)
                    or not field_value.strip()
                    or len(field_value.strip()) > maximum
                ):
                    raise invalid()
                normalized[field] = field_value.strip()
            medicines.append(normalized)
        return medicines

    @staticmethod
    def _parse_optional_id(value: Any, *, field: str) -> int | None:
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise PrescriptionService._validation_error(
                field,
                f"{field} must be a positive integer.",
            )
        return value

    @staticmethod
    def _validation_error(field: str, message: str) -> ApiError:
        return ApiError(
            code="validation_error",
            message="One or more fields are invalid.",
            status_code=400,
            details={"fields": {field: message}},
        )

    @staticmethod
    def _invalid_extraction_error() -> ApiError:
        return ApiError(
            code="invalid_prescription_output",
            message="Prescription extraction returned a schema-invalid response.",
            status_code=502,
        )

    @staticmethod
    def _not_found_error(resource: str) -> ApiError:
        return ApiError(
            code=f"{resource}_not_found",
            message=f"The {resource.replace('_', ' ')} was not found.",
            status_code=404,
        )
