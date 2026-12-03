from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import Date, DateTime, Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db


class HealthReport(db.Model):
    __tablename__ = "health_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    subject_member_id: Mapped[int | None] = mapped_column(
        ForeignKey("family_members.id"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    report_type: Mapped[str] = mapped_column(String(50), nullable=False)
    report_date: Mapped[date] = mapped_column(Date, nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size: Mapped[int] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "subject_member_id": self.subject_member_id,
            "title": self.title,
            "report_type": self.report_type,
            "report_date": self.report_date.isoformat(),
            "original_filename": self.original_filename,
            "mime_type": self.mime_type,
            "file_size": self.file_size,
            "created_at": self.created_at.isoformat(),
        }


class PrescriptionRecord(db.Model):
    __tablename__ = "prescription_records"
    __table_args__ = (
        UniqueConstraint(
            "source_report_id",
            name="uq_prescription_records_source_report",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    subject_member_id: Mapped[int | None] = mapped_column(
        ForeignKey("family_members.id"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    prescription_date: Mapped[date] = mapped_column(Date, nullable=False)
    source_report_id: Mapped[int | None] = mapped_column(
        ForeignKey("health_reports.id"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "subject_member_id": self.subject_member_id,
            "title": self.title,
            "prescription_date": self.prescription_date.isoformat(),
            "source_report_id": self.source_report_id,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
        }


class PrescriptionDraftItem(db.Model):
    __tablename__ = "prescription_draft_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    prescription_record_id: Mapped[int] = mapped_column(
        ForeignKey("prescription_records.id"),
        nullable=False,
    )
    medicine: Mapped[str] = mapped_column(String(150), nullable=False)
    dose: Mapped[str] = mapped_column(String(100), nullable=False)
    frequency: Mapped[str] = mapped_column(String(100), nullable=False)

    def to_dict(self) -> dict[str, str]:
        return {
            "medicine": self.medicine,
            "dose": self.dose,
            "frequency": self.frequency,
        }


class ElectronicPrescription(db.Model):
    __tablename__ = "electronic_prescriptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int] = mapped_column(
        ForeignKey("appointments.id"),
        nullable=False,
    )
    doctor_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    patient_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    source_record_id: Mapped[int | None] = mapped_column(
        ForeignKey("prescription_records.id"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="issued")
    issued_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class ElectronicPrescriptionItem(db.Model):
    __tablename__ = "electronic_prescription_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    electronic_prescription_id: Mapped[int] = mapped_column(
        ForeignKey("electronic_prescriptions.id"),
        nullable=False,
    )
    medicine: Mapped[str] = mapped_column(String(150), nullable=False)
    dose: Mapped[str] = mapped_column(String(100), nullable=False)
    frequency: Mapped[str] = mapped_column(String(100), nullable=False)

    def to_dict(self) -> dict[str, str]:
        return {
            "medicine": self.medicine,
            "dose": self.dose,
            "frequency": self.frequency,
        }


class VitalRecord(db.Model):
    __tablename__ = "vital_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    subject_member_id: Mapped[int | None] = mapped_column(
        ForeignKey("family_members.id"),
        nullable=True,
    )
    vital_type: Mapped[str] = mapped_column(String(50), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    measured_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "subject_member_id": self.subject_member_id,
            "vital_type": self.vital_type,
            "value": self.value,
            "unit": self.unit,
            "measured_at": self.measured_at.isoformat(),
            "note": self.note,
        }


class LabAnalysis(db.Model):
    __tablename__ = "lab_analyses"

    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("health_reports.id"),
        unique=True,
        nullable=False,
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    summary: Mapped[str] = mapped_column(String(1000), nullable=False)
    uncertainty: Mapped[str] = mapped_column(String(500), nullable=False)
    safety_guidance: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "report_id": self.report_id,
            "status": self.status,
            "summary": self.summary,
            "uncertainty": self.uncertainty,
            "safety_guidance": self.safety_guidance,
            "created_at": self.created_at.isoformat(),
        }


class LabResult(db.Model):
    __tablename__ = "lab_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("lab_analyses.id"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    value: Mapped[str] = mapped_column(String(100), nullable=False)
    unit: Mapped[str | None] = mapped_column(String(50), nullable=True)
    reference_range: Mapped[str | None] = mapped_column(String(150), nullable=True)
    uncertainty: Mapped[str | None] = mapped_column(String(300), nullable=True)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "reference_range": self.reference_range,
            "uncertain": self.uncertainty,
        }
