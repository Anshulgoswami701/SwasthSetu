from datetime import date, datetime, time, timedelta
from typing import Any

from app.models.appointment import (
    Appointment,
    AppointmentSlot,
    DoctorAvailability,
)
from app.repositories.appointment_repository import (
    AppointmentConflictError,
    AppointmentRepository,
)
from app.utils.errors import ApiError


class AppointmentService:
    def __init__(self, repository: AppointmentRepository | None = None) -> None:
        self._repository = repository or AppointmentRepository()

    def list_verified_doctors(self) -> list[dict[str, int | str | bool]]:
        return [
            {
                "id": doctor.id,
                "email": doctor.email,
                "is_verified": True,
            }
            for doctor in self._repository.list_verified_active_doctors()
        ]

    def set_availability(
        self,
        *,
        doctor_id: int,
        payload: dict[str, Any],
    ) -> list[AppointmentSlot]:
        for field in ("available_date", "start_time", "end_time", "slot_duration_minutes"):
            if field not in payload:
                raise ApiError(
                    code="missing_required_fields",
                    message="One or more required fields are missing.",
                    status_code=400,
                    details={"fields": [field]},
                )
        unexpected = set(payload) - {
            "available_date",
            "start_time",
            "end_time",
            "slot_duration_minutes",
        }
        if unexpected:
            raise ApiError(
                code="unexpected_fields",
                message="The request contains unsupported fields.",
                status_code=400,
                details={"fields": sorted(unexpected)},
            )

        available_date = self._parse_date(payload["available_date"])
        start = self._parse_time(payload["start_time"])
        end = self._parse_time(payload["end_time"])
        duration = payload["slot_duration_minutes"]
        if (
            isinstance(duration, bool)
            or not isinstance(duration, int)
            or duration < 5
            or duration > 240
        ):
            raise self._validation_error(
                "slot_duration_minutes",
                "Slot duration must be an integer between 5 and 240.",
            )
        if end <= start:
            raise self._validation_error(
                "end_time",
                "End time must be after start time.",
            )

        availability = DoctorAvailability(
            doctor_id=doctor_id,
            available_date=available_date,
            start_time=start,
            end_time=end,
            slot_duration_minutes=duration,
        )
        try:
            self._repository.add_availability(availability)
        except AppointmentConflictError:
            raise ApiError(
                code="availability_conflict",
                message="This availability window already exists.",
                status_code=409,
            ) from None

        slots: list[AppointmentSlot] = []
        cursor = datetime.combine(available_date, start)
        window_end = datetime.combine(available_date, end)
        while cursor + timedelta(minutes=duration) <= window_end:
            slots.append(
                AppointmentSlot(
                    doctor_id=doctor_id,
                    slot_start=cursor,
                    slot_end=cursor + timedelta(minutes=duration),
                    is_active=True,
                )
            )
            cursor += timedelta(minutes=duration)
        return self._repository.create_slots(slots)

    def list_slots(
        self,
        *,
        doctor_id: int,
        target_date: date,
    ) -> list[AppointmentSlot]:
        return self._repository.list_slots(
            doctor_id=doctor_id,
            target_date=target_date,
        )

    def book(self, *, patient_id: int, slot_id: int) -> Appointment:
        slot = self._repository.lock_slot(slot_id)
        if (
            slot is None
            or not slot.is_active
            or not self._repository.is_verified_doctor(slot.doctor_id)
        ):
            raise self._slot_conflict_error()
        if self._repository.patient_has_overlap(
            patient_id=patient_id,
            slot=slot,
        ):
            raise ApiError(
                code="patient_appointment_overlap",
                message="The patient already has an appointment at this time.",
                status_code=409,
            )
        slot.is_active = False
        appointment = Appointment(
            patient_id=patient_id,
            doctor_id=slot.doctor_id,
            slot_id=slot.id,
            status="booked",
        )
        try:
            return self._repository.create_booking(appointment)
        except AppointmentConflictError:
            raise self._slot_conflict_error() from None

    def cancel(self, *, patient_id: int, appointment_id: int) -> Appointment:
        appointment = self._repository.get_owned_appointment(
            patient_id=patient_id,
            appointment_id=appointment_id,
        )
        if appointment is None:
            raise self._appointment_not_found_error()
        if appointment.status != "booked":
            raise ApiError(
                code="appointment_not_active",
                message="Only booked appointments can be cancelled.",
                status_code=409,
            )
        slot = self._repository.lock_slot(appointment.slot_id)
        if slot is not None:
            slot.is_active = True
        appointment.status = "cancelled"
        appointment.slot_id = None
        return self._repository.save_appointment(appointment)

    def reschedule(
        self,
        *,
        patient_id: int,
        appointment_id: int,
        new_slot_id: int,
    ) -> Appointment:
        appointment = self._repository.get_owned_appointment(
            patient_id=patient_id,
            appointment_id=appointment_id,
        )
        if appointment is None:
            raise self._appointment_not_found_error()
        if appointment.status != "booked":
            raise ApiError(
                code="appointment_not_active",
                message="Only booked appointments can be rescheduled.",
                status_code=409,
            )

        old_slot = self._repository.lock_slot(appointment.slot_id)
        new_slot = self._repository.lock_slot(new_slot_id)
        if (
            new_slot is None
            or not new_slot.is_active
            or not self._repository.is_verified_doctor(new_slot.doctor_id)
        ):
            raise self._slot_conflict_error()
        if self._repository.patient_has_overlap(
            patient_id=patient_id,
            slot=new_slot,
            exclude_appointment_id=appointment.id,
        ):
            raise ApiError(
                code="patient_appointment_overlap",
                message="The patient already has an appointment at this time.",
                status_code=409,
            )

        if old_slot is not None:
            old_slot.is_active = True
        new_slot.is_active = False
        appointment.slot_id = new_slot.id
        appointment.doctor_id = new_slot.doctor_id
        try:
            return self._repository.save_appointment(appointment)
        except AppointmentConflictError:
            raise self._slot_conflict_error() from None

    def list_patient_appointments(self, patient_id: int) -> list[Appointment]:
        return self._repository.list_patient_appointments(patient_id)

    @staticmethod
    def _parse_date(value: Any) -> date:
        if not isinstance(value, str):
            raise AppointmentService._validation_error(
                "available_date",
                "available_date must use YYYY-MM-DD format.",
            )
        try:
            parsed = date.fromisoformat(value)
        except ValueError:
            raise AppointmentService._validation_error(
                "available_date",
                "available_date must use YYYY-MM-DD format.",
            ) from None
        if parsed < date.today():
            raise AppointmentService._validation_error(
                "available_date",
                "available_date cannot be in the past.",
            )
        return parsed

    @staticmethod
    def _parse_time(value: Any) -> time:
        if not isinstance(value, str):
            raise AppointmentService._validation_error(
                "start_time",
                "Time must use HH:MM format.",
            )
        try:
            return time.fromisoformat(value)
        except ValueError:
            raise AppointmentService._validation_error(
                "start_time",
                "Time must use HH:MM format.",
            ) from None

    @staticmethod
    def _validation_error(field: str, message: str) -> ApiError:
        return ApiError(
            code="validation_error",
            message="One or more fields are invalid.",
            status_code=400,
            details={"fields": {field: message}},
        )

    @staticmethod
    def _slot_conflict_error() -> ApiError:
        return ApiError(
            code="slot_conflict",
            message="This slot is no longer available.",
            status_code=409,
        )

    @staticmethod
    def _appointment_not_found_error() -> ApiError:
        return ApiError(
            code="appointment_not_found",
            message="The appointment was not found.",
            status_code=404,
        )
