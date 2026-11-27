from sqlalchemy import select

from app.extensions import db
from app.models.patient import FamilyMember, PatientProfile


class PatientRepository:
    def get_profile(self, user_id: int) -> PatientProfile | None:
        return db.session.scalar(
            select(PatientProfile).where(PatientProfile.user_id == user_id)
        )

    def save_profile(
        self,
        *,
        user_id: int,
        values: dict,
    ) -> PatientProfile:
        profile = self.get_profile(user_id)
        if profile is None:
            profile = PatientProfile(user_id=user_id)
            db.session.add(profile)
        for field, value in values.items():
            setattr(profile, field, value)
        db.session.commit()
        return profile

    def list_family_members(self, user_id: int) -> list[FamilyMember]:
        return list(
            db.session.scalars(
                select(FamilyMember)
                .where(FamilyMember.user_id == user_id)
                .order_by(FamilyMember.id)
            )
        )

    def get_family_member(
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

    def create_family_member(
        self,
        *,
        user_id: int,
        values: dict,
    ) -> FamilyMember:
        member = FamilyMember(user_id=user_id, **values)
        db.session.add(member)
        db.session.commit()
        return member

    def update_family_member(
        self,
        member: FamilyMember,
        values: dict,
    ) -> FamilyMember:
        for field, value in values.items():
            setattr(member, field, value)
        db.session.commit()
        return member

    def delete_family_member(self, member: FamilyMember) -> None:
        db.session.delete(member)
        db.session.commit()
