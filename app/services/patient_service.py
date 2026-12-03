from datetime import date
from typing import Any

from app.models.patient import FamilyMember, PatientProfile
from app.repositories.patient_repository import PatientRepository
from app.utils.errors import ApiError


PROFILE_FIELDS = {
    "full_name",
    "phone",
    "date_of_birth",
    "gender",
    "blood_group",
    "address",
}
FAMILY_FIELDS = {"name", "relationship", "date_of_birth", "gender", "blood_group"}


class PatientService:
    def __init__(self, repository: PatientRepository | None = None) -> None:
        self._repository = repository or PatientRepository()

    def get_profile(self, user_id: int) -> PatientProfile | None:
        return self._repository.get_profile(user_id)

    def update_profile(self, user_id: int, payload: dict[str, Any]) -> PatientProfile:
        unexpected = set(payload) - PROFILE_FIELDS
        if unexpected:
            raise self._unexpected_fields_error(unexpected)
        values = self._validate_optional_fields(payload)
        return self._repository.save_profile(user_id=user_id, values=values)

    def list_family_members(self, user_id: int) -> list[FamilyMember]:
        return self._repository.list_family_members(user_id)

    def get_family_member(self, user_id: int, member_id: int) -> FamilyMember:
        member = self._repository.get_family_member(
            user_id=user_id,
            member_id=member_id,
        )
        if member is None:
            raise self._family_member_not_found_error()
        return member

    def create_family_member(
        self,
        user_id: int,
        payload: dict[str, Any],
    ) -> FamilyMember:
        for field in ("name", "relationship"):
            if field not in payload:
                raise ApiError(
                    code="missing_required_fields",
                    message="One or more required fields are missing.",
                    status_code=400,
                    details={"fields": [field]},
                )
        unexpected = set(payload) - FAMILY_FIELDS
        if unexpected:
            raise self._unexpected_fields_error(unexpected)
        values = self._validate_family_fields(payload, creating=True)
        return self._repository.create_family_member(user_id=user_id, values=values)

    def update_family_member(
        self,
        user_id: int,
        member_id: int,
        payload: dict[str, Any],
    ) -> FamilyMember:
        member = self.get_family_member(user_id, member_id)
        unexpected = set(payload) - FAMILY_FIELDS
        if unexpected:
            raise self._unexpected_fields_error(unexpected)
        values = self._validate_family_fields(payload, creating=False)
        return self._repository.update_family_member(member, values)

    def delete_family_member(self, user_id: int, member_id: int) -> None:
        member = self.get_family_member(user_id, member_id)
        if self._repository.family_member_has_health_records(
            user_id=user_id,
            member_id=member.id,
        ):
            raise ApiError(
                code="family_member_has_health_records",
                message=(
                    "Remove this family member's reports, vitals, and "
                    "prescription records before deleting the family member."
                ),
                status_code=409,
            )
        self._repository.delete_family_member(member)

    def _validate_optional_fields(self, payload: dict[str, Any]) -> dict[str, Any]:
        values: dict[str, Any] = {}
        max_lengths = {
            "full_name": 120,
            "phone": 20,
            "gender": 30,
            "blood_group": 10,
            "address": 500,
        }
        for field in PROFILE_FIELDS:
            if field not in payload:
                continue
            value = payload[field]
            if value is None:
                values[field] = None
            elif field == "date_of_birth":
                values[field] = self._parse_date(field, value)
            elif isinstance(value, str):
                value = value.strip()
                if len(value) > max_lengths[field]:
                    raise self._field_validation_error(field, f"{field} is too long.")
                values[field] = value or None
            else:
                raise self._field_validation_error(field, f"{field} must be a string.")
        return values

    def _validate_family_fields(
        self,
        payload: dict[str, Any],
        *,
        creating: bool,
    ) -> dict[str, Any]:
        values: dict[str, Any] = {}
        max_lengths = {
            "name": 120,
            "relationship": 50,
            "gender": 30,
            "blood_group": 10,
        }
        for field in FAMILY_FIELDS:
            if field not in payload:
                continue
            value = payload[field]
            if field == "date_of_birth":
                values[field] = None if value is None else self._parse_date(field, value)
            elif value is None:
                values[field] = None
            elif isinstance(value, str):
                value = value.strip()
                if not value and creating and field in {"name", "relationship"}:
                    raise self._field_validation_error(field, f"{field} is required.")
                if len(value) > max_lengths[field]:
                    raise self._field_validation_error(field, f"{field} is too long.")
                values[field] = value
            else:
                raise self._field_validation_error(field, f"{field} must be a string.")
        return values

    @staticmethod
    def _parse_date(field: str, value: Any) -> date:
        if not isinstance(value, str):
            raise PatientService._field_validation_error_static(
                field,
                f"{field} must use YYYY-MM-DD format.",
            )
        try:
            parsed = date.fromisoformat(value)
        except ValueError:
            raise PatientService._field_validation_error_static(
                field,
                f"{field} must use YYYY-MM-DD format.",
            ) from None
        if parsed > date.today():
            raise PatientService._field_validation_error_static(
                field,
                f"{field} cannot be in the future.",
            )
        return parsed

    @staticmethod
    def _field_validation_error_static(field: str, message: str) -> ApiError:
        return ApiError(
            code="validation_error",
            message="One or more fields are invalid.",
            status_code=400,
            details={"fields": {field: message}},
        )

    def _field_validation_error(self, field: str, message: str) -> ApiError:
        return self._field_validation_error_static(field, message)

    @staticmethod
    def _unexpected_fields_error(fields: set[str]) -> ApiError:
        return ApiError(
            code="unexpected_fields",
            message="The request contains unsupported fields.",
            status_code=400,
            details={"fields": sorted(fields)},
        )

    @staticmethod
    def _family_member_not_found_error() -> ApiError:
        return ApiError(
            code="family_member_not_found",
            message="The family member was not found.",
            status_code=404,
        )
