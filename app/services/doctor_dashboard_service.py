from datetime import date, datetime, time, timedelta
from typing import Any

from app.models.appointment import Appointment, AppointmentSlot
from app.models.patient import PatientProfile
from app.models.user import User
from app.repositories.doctor_dashboard_repository import DoctorDashboardRepository
from app.utils.errors import ApiError


class DoctorDashboardService:
    def __init__(
        self,
        repository: DoctorDashboardRepository | None = None,
    ) -> None:
        self._repository = repository or DoctorDashboardRepository()

    def get_dashboard(self, doctor_id: int) -> dict[str, Any]:
        today = date.today()
        starts_at = datetime.combine(today, time.min)
        ends_at = starts_at + timedelta(days=1)
        rows = self._repository.list_appointments(
            doctor_id=doctor_id,
            starts_at=starts_at,
            ends_at=ends_at,
        )
        return {
            "date": today.isoformat(),
            "appointments": [
                self._serialize_appointment(appointment, slot, patient, profile)
                for appointment, slot, patient, profile in rows
            ],
        }

    def get_patient_history(
        self,
        *,
        doctor_id: int,
        appointment_id: int,
    ) -> dict[str, Any]:
        appointment = self._repository.get_booked_appointment(
            doctor_id=doctor_id,
            appointment_id=appointment_id,
        )
        if appointment is None:
            raise self._not_found_error("appointment")

        patient = self._repository.get_patient(appointment.patient_id)
        if patient is None:
            raise self._not_found_error("patient")
        profile = self._repository.get_patient_profile(patient.id)
        reports = self._repository.list_patient_reports(patient.id)
        vitals = self._repository.list_patient_vitals(patient.id)
        return {
            "appointment": appointment.to_dict(),
            "patient": {
                **patient.to_public_dict(),
                "profile": profile.to_dict() if profile else None,
            },
            "health_history": {
                "reports": [report.to_dict() for report in reports],
                "vitals": [vital.to_dict() for vital in vitals],
            },
        }

    @staticmethod
    def _serialize_appointment(
        appointment: Appointment,
        slot: AppointmentSlot,
        patient: User,
        profile: PatientProfile | None,
    ) -> dict[str, Any]:
        return {
            "id": appointment.id,
            "status": appointment.status,
            "slot": slot.to_dict(),
            "patient": {
                "id": patient.id,
                "display_name": (
                    profile.full_name if profile and profile.full_name else patient.email
                ),
                "email": patient.email,
            },
        }

    @staticmethod
    def _not_found_error(resource: str) -> ApiError:
        return ApiError(
            code=f"{resource}_not_found",
            message=f"The {resource} was not found.",
            status_code=404,
        )
