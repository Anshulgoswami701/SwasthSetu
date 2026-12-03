from sqlalchemy import select

from app.extensions import db
from app.models.health import HealthReport, LabAnalysis, PrescriptionRecord, VitalRecord
from app.models.patient import FamilyMember


class HealthRepository:
    def get_owned_family_member(
        self,
        *,
        user_id: int,
        member_id: int,
    ) -> FamilyMember | None:
        return db.session.scalar(
            select(FamilyMember).where(
                FamilyMember.id == member_id,
                FamilyMember.user_id == user_id,
            )
        )

    def create_report(self, report: HealthReport) -> HealthReport:
        db.session.add(report)
        db.session.commit()
        return report

    def list_reports(
        self,
        *,
        user_id: int,
        subject_member_id: int | None = None,
        filter_subject: bool = False,
    ) -> list[HealthReport]:
        query = select(HealthReport).where(HealthReport.user_id == user_id)
        if filter_subject and subject_member_id is None:
            query = query.where(HealthReport.subject_member_id.is_(None))
        elif subject_member_id is not None:
            query = query.where(HealthReport.subject_member_id == subject_member_id)
        query = query.order_by(HealthReport.report_date.desc(), HealthReport.id.desc())
        return list(db.session.scalars(query))

    def report_has_related_records(self, *, report_id: int) -> bool:
        analysis_id = db.session.scalar(
            select(LabAnalysis.id)
            .where(LabAnalysis.report_id == report_id)
            .limit(1)
        )
        if analysis_id is not None:
            return True
        prescription_id = db.session.scalar(
            select(PrescriptionRecord.id)
            .where(PrescriptionRecord.source_report_id == report_id)
            .limit(1)
        )
        return prescription_id is not None

    def get_report(self, *, user_id: int, report_id: int) -> HealthReport | None:
        return db.session.scalar(
            select(HealthReport).where(
                HealthReport.id == report_id,
                HealthReport.user_id == user_id,
            )
        )

    def delete_report(self, report: HealthReport) -> None:
        db.session.delete(report)
        db.session.commit()

    def create_vital(self, vital: VitalRecord) -> VitalRecord:
        db.session.add(vital)
        db.session.commit()
        return vital

    def list_vitals(
        self,
        *,
        user_id: int,
        subject_member_id: int | None = None,
        vital_type: str | None = None,
        filter_subject: bool = False,
    ) -> list[VitalRecord]:
        query = select(VitalRecord).where(VitalRecord.user_id == user_id)
        if filter_subject and subject_member_id is None:
            query = query.where(VitalRecord.subject_member_id.is_(None))
        elif subject_member_id is not None:
            query = query.where(VitalRecord.subject_member_id == subject_member_id)
        if vital_type is not None:
            query = query.where(VitalRecord.vital_type == vital_type)
        query = query.order_by(VitalRecord.measured_at.desc(), VitalRecord.id.desc())
        return list(db.session.scalars(query))
