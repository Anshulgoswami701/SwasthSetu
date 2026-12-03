from typing import Literal

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.appointment import Appointment
from app.models.health import (
    ElectronicPrescription,
    ElectronicPrescriptionItem,
    PrescriptionDraftItem,
    PrescriptionRecord,
)

PrescriptionOwner = Literal["patient_id", "doctor_id"]


class PrescriptionRepository:
    def list_extracted_drafts(self, user_id: int) -> list[PrescriptionRecord]:
        return list(
            db.session.scalars(
                select(PrescriptionRecord)
                .where(
                    PrescriptionRecord.user_id == user_id,
                    PrescriptionRecord.status == "extracted_draft",
                    PrescriptionRecord.subject_member_id.is_(None),
                )
                .order_by(
                    PrescriptionRecord.prescription_date.desc(),
                    PrescriptionRecord.id.desc(),
                )
            )
        )

    def get_extracted_draft_for_report(
        self,
        *,
        user_id: int,
        report_id: int,
    ) -> PrescriptionRecord | None:
        return db.session.scalar(
            select(PrescriptionRecord).where(
                PrescriptionRecord.user_id == user_id,
                PrescriptionRecord.source_report_id == report_id,
                PrescriptionRecord.status == "extracted_draft",
            )
        )

    def get_owned_draft(
        self,
        *,
        user_id: int,
        draft_id: int,
    ) -> PrescriptionRecord | None:
        return db.session.scalar(
            select(PrescriptionRecord).where(
                PrescriptionRecord.id == draft_id,
                PrescriptionRecord.user_id == user_id,
                PrescriptionRecord.status == "extracted_draft",
            )
        )

    def get_draft_items(self, draft_id: int) -> list[PrescriptionDraftItem]:
        return list(
            db.session.scalars(
                select(PrescriptionDraftItem)
                .where(PrescriptionDraftItem.prescription_record_id == draft_id)
                .order_by(PrescriptionDraftItem.id)
            )
        )

    def create_extracted_draft(
        self,
        *,
        draft: PrescriptionRecord,
        items: list[PrescriptionDraftItem],
    ) -> PrescriptionRecord:
        try:
            db.session.add(draft)
            db.session.flush()
            for item in items:
                item.prescription_record_id = draft.id
            db.session.add_all(items)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            existing = self.get_extracted_draft_for_report(
                user_id=draft.user_id,
                report_id=draft.source_report_id,
            )
            if existing is not None:
                return existing
            raise
        return draft

    def replace_draft_items(
        self,
        *,
        draft_id: int,
        items: list[PrescriptionDraftItem],
    ) -> None:
        db.session.execute(
            delete(PrescriptionDraftItem).where(
                PrescriptionDraftItem.prescription_record_id == draft_id
            )
        )
        db.session.add_all(items)
        db.session.commit()

    def get_appointment(self, appointment_id: int) -> Appointment | None:
        return db.session.get(Appointment, appointment_id)

    def create_electronic_prescription(
        self,
        *,
        prescription: ElectronicPrescription,
        items: list[ElectronicPrescriptionItem],
    ) -> ElectronicPrescription:
        db.session.add(prescription)
        db.session.flush()
        for item in items:
            item.electronic_prescription_id = prescription.id
        db.session.add_all(items)
        db.session.commit()
        return prescription

    def get_electronic_prescription(
        self,
        *,
        prescription_id: int,
        owner_field: PrescriptionOwner,
        owner_id: int,
    ) -> ElectronicPrescription | None:
        if owner_field == "patient_id":
            owner_column = ElectronicPrescription.patient_id
        elif owner_field == "doctor_id":
            owner_column = ElectronicPrescription.doctor_id
        else:
            raise ValueError("Unsupported prescription owner field.")
        return db.session.scalar(
            select(ElectronicPrescription).where(
                ElectronicPrescription.id == prescription_id,
                owner_column == owner_id,
            )
        )

    def list_electronic_prescriptions(
        self,
        *,
        owner_field: PrescriptionOwner,
        owner_id: int,
    ) -> list[ElectronicPrescription]:
        if owner_field == "patient_id":
            owner_column = ElectronicPrescription.patient_id
        elif owner_field == "doctor_id":
            owner_column = ElectronicPrescription.doctor_id
        else:
            raise ValueError("Unsupported prescription owner field.")
        return list(
            db.session.scalars(
                select(ElectronicPrescription)
                .where(owner_column == owner_id)
                .order_by(ElectronicPrescription.issued_at.desc())
            )
        )

    def get_electronic_prescription_items(
        self,
        prescription_id: int,
    ) -> list[ElectronicPrescriptionItem]:
        return list(
            db.session.scalars(
                select(ElectronicPrescriptionItem)
                .where(
                    ElectronicPrescriptionItem.electronic_prescription_id
                    == prescription_id
                )
                .order_by(ElectronicPrescriptionItem.id)
            )
        )
