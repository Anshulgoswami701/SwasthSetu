from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.appointment import (
    Appointment,
    AppointmentSlot,
    DoctorAvailability,
)
from app.models.user import User


class AppointmentConflictError(Exception):
    pass


class AppointmentRepository:
    def list_verified_active_doctors(self) -> list[User]:
        return list(
            db.session.scalars(
                select(User)
                .where(
                    User.role == "doctor",
                    User.is_verified.is_(True),
                    User.is_active.is_(True),
                )
                .order_by(User.email)
            )
        )

    def add_availability(self, availability: DoctorAvailability) -> DoctorAvailability:
        db.session.add(availability)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise AppointmentConflictError
        return availability

    def list_availability(
        self,
        *,
        doctor_id: int,
        available_date: date,
    ) -> list[DoctorAvailability]:
        return list(
            db.session.scalars(
                select(DoctorAvailability).where(
                    DoctorAvailability.doctor_id == doctor_id,
                    DoctorAvailability.available_date == available_date,
                )
            )
        )

    def create_slots(self, slots: list[AppointmentSlot]) -> list[AppointmentSlot]:
        db.session.add_all(slots)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
        return [
            db.session.scalar(
                select(AppointmentSlot).where(
                    AppointmentSlot.doctor_id == slot.doctor_id,
                    AppointmentSlot.slot_start == slot.slot_start,
                )
            )
            for slot in slots
        ]

    def list_slots(
        self,
        *,
        doctor_id: int,
        target_date: date,
    ) -> list[AppointmentSlot]:
        day_start = datetime.combine(target_date, datetime.min.time())
        day_end = datetime.combine(target_date, datetime.max.time())
        return list(
            db.session.scalars(
                select(AppointmentSlot)
                .join(User, User.id == AppointmentSlot.doctor_id)
                .where(
                    AppointmentSlot.doctor_id == doctor_id,
                    AppointmentSlot.is_active.is_(True),
                    User.role == "doctor",
                    User.is_verified.is_(True),
                    User.is_active.is_(True),
                    AppointmentSlot.slot_start >= day_start,
                    AppointmentSlot.slot_start <= day_end,
                )
                .order_by(AppointmentSlot.slot_start)
            )
        )

    def is_verified_doctor(self, doctor_id: int) -> bool:
        return (
            db.session.scalar(
                select(User.id).where(
                    User.id == doctor_id,
                    User.role == "doctor",
                    User.is_verified.is_(True),
                    User.is_active.is_(True),
                )
            )
            is not None
        )

    def lock_slot(self, slot_id: int) -> AppointmentSlot | None:
        return db.session.scalar(
            select(AppointmentSlot)
            .where(AppointmentSlot.id == slot_id)
            .with_for_update()
        )

    def get_appointment(self, appointment_id: int) -> Appointment | None:
        return db.session.get(Appointment, appointment_id)

    def get_owned_appointment(
        self,
        *,
        patient_id: int,
        appointment_id: int,
    ) -> Appointment | None:
        return db.session.scalar(
            select(Appointment).where(
                Appointment.id == appointment_id,
                Appointment.patient_id == patient_id,
            )
        )

    def patient_has_overlap(
        self,
        *,
        patient_id: int,
        slot: AppointmentSlot,
        exclude_appointment_id: int | None = None,
    ) -> bool:
        query = (
            select(Appointment)
            .join(AppointmentSlot, Appointment.slot_id == AppointmentSlot.id)
            .where(
                Appointment.patient_id == patient_id,
                Appointment.status == "booked",
                AppointmentSlot.slot_start < slot.slot_end,
                AppointmentSlot.slot_end > slot.slot_start,
            )
        )
        if exclude_appointment_id is not None:
            query = query.where(Appointment.id != exclude_appointment_id)
        return db.session.scalar(query.limit(1)) is not None

    def create_booking(self, appointment: Appointment) -> Appointment:
        db.session.add(appointment)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise AppointmentConflictError
        return appointment

    def save_appointment(self, appointment: Appointment) -> Appointment:
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise AppointmentConflictError
        return appointment

    def list_patient_appointments(self, patient_id: int) -> list[Appointment]:
        return list(
            db.session.scalars(
                select(Appointment)
                .where(Appointment.patient_id == patient_id)
                .order_by(Appointment.id.desc())
            )
        )
