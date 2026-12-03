from datetime import datetime

from sqlalchemy import select

from app.extensions import db
from app.models.appointment import Appointment, AppointmentSlot
from app.models.health import HealthReport, VitalRecord
from app.models.patient import PatientProfile
from app.models.user import User


class DoctorDashboardRepository:
    def list_appointments(
        self,
        *,
        doctor_id: int,
        starts_at: datetime,
        ends_at: datetime,
    ) -> list[tuple[Appointment, AppointmentSlot, User, PatientProfile | None]]:
        rows = db.session.execute(
            select(Appointment, AppointmentSlot, User, PatientProfile)
            .join(AppointmentSlot, Appointment.slot_id == AppointmentSlot.id)
            .join(User, User.id == Appointment.patient_id)
            .outerjoin(PatientProfile, PatientProfile.user_id == User.id)
            .where(
                Appointment.doctor_id == doctor_id,
                Appointment.status == "booked",
                AppointmentSlot.slot_start >= starts_at,
                AppointmentSlot.slot_start < ends_at,
            )
            .order_by(AppointmentSlot.slot_start, Appointment.id)
        )
        return [
            (appointment, slot, patient, profile)
            for appointment, slot, patient, profile in rows
        ]

    def get_booked_appointment(
        self,
        *,
        doctor_id: int,
        appointment_id: int,
    ) -> Appointment | None:
        return db.session.scalar(
            select(Appointment).where(
                Appointment.id == appointment_id,
                Appointment.doctor_id == doctor_id,
                Appointment.status == "booked",
            )
        )

    def get_patient(self, patient_id: int) -> User | None:
        return db.session.scalar(
            select(User).where(
                User.id == patient_id,
                User.role == "patient",
                User.is_active.is_(True),
            )
        )

    def get_patient_profile(self, patient_id: int) -> PatientProfile | None:
        return db.session.scalar(
            select(PatientProfile).where(PatientProfile.user_id == patient_id)
        )

    def list_patient_reports(self, patient_id: int) -> list[HealthReport]:
        return list(
            db.session.scalars(
                select(HealthReport)
                .where(
                    HealthReport.user_id == patient_id,
                    HealthReport.subject_member_id.is_(None),
                )
                .order_by(HealthReport.report_date.desc(), HealthReport.id.desc())
            )
        )

    def list_patient_vitals(self, patient_id: int) -> list[VitalRecord]:
        return list(
            db.session.scalars(
                select(VitalRecord)
                .where(
                    VitalRecord.user_id == patient_id,
                    VitalRecord.subject_member_id.is_(None),
                )
                .order_by(VitalRecord.measured_at.desc(), VitalRecord.id.desc())
            )
        )
