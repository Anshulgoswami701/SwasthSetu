from datetime import datetime

from sqlalchemy import func, select

from app.extensions import db
from app.models.appointment import Appointment, AppointmentSlot
from app.models.user import User


class AdminRepository:
    def get_dashboard_counts(
        self,
        *,
        starts_at: datetime,
        ends_at: datetime,
    ) -> dict[str, int]:
        role_counts = dict(
            db.session.execute(
                select(User.role, func.count(User.id)).group_by(User.role)
            ).all()
        )
        appointments_today = db.session.scalar(
            select(func.count(Appointment.id))
            .select_from(Appointment)
            .join(AppointmentSlot, Appointment.slot_id == AppointmentSlot.id)
            .where(
                Appointment.status == "booked",
                AppointmentSlot.slot_start >= starts_at,
                AppointmentSlot.slot_start < ends_at,
            )
        )
        booked_appointments = db.session.scalar(
            select(func.count(Appointment.id)).where(Appointment.status == "booked")
        )
        verified_doctors = db.session.scalar(
            select(func.count(User.id)).where(
                User.role == "doctor",
                User.is_verified.is_(True),
            )
        )
        active_users = db.session.scalar(
            select(func.count(User.id)).where(User.is_active.is_(True))
        )
        total_doctors = role_counts.get("doctor", 0)
        return {
            "active_users": active_users or 0,
            "patients": role_counts.get("patient", 0),
            "doctors": total_doctors,
            "verified_doctors": verified_doctors or 0,
            "pending_doctor_verifications": total_doctors - (verified_doctors or 0),
            "booked_appointments": booked_appointments or 0,
            "appointments_today": appointments_today or 0,
        }

    def list_doctors(self) -> list[User]:
        return list(
            db.session.scalars(
                select(User)
                .where(User.role == "doctor")
                .order_by(User.is_verified, User.created_at.desc(), User.id)
            )
        )

    def get_doctor(self, doctor_id: int) -> User | None:
        return db.session.scalar(
            select(User).where(
                User.id == doctor_id,
                User.role == "doctor",
            )
        )

    def save_doctor(self, doctor: User) -> User:
        db.session.commit()
        return doctor
