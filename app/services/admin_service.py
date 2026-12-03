from datetime import date, datetime, time, timedelta, timezone
from typing import Any

from app.models.user import User
from app.repositories.admin_repository import AdminRepository
from app.utils.errors import ApiError


class AdminService:
    def __init__(self, repository: AdminRepository | None = None) -> None:
        self._repository = repository or AdminRepository()

    def get_dashboard(self) -> dict[str, int | str]:
        today = date.today()
        starts_at = datetime.combine(today, time.min)
        counts = self._repository.get_dashboard_counts(
            starts_at=starts_at,
            ends_at=starts_at + timedelta(days=1),
        )
        return {"date": today.isoformat(), **counts}

    def list_doctors(self) -> list[dict[str, Any]]:
        return [self._serialize_doctor(doctor) for doctor in self._repository.list_doctors()]

    def set_doctor_verification(
        self,
        *,
        doctor_id: int,
        admin_id: int,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        unexpected = set(payload) - {"verified"}
        if unexpected:
            raise ApiError(
                code="unexpected_fields",
                message="The request contains unsupported fields.",
                status_code=400,
                details={"fields": sorted(unexpected)},
            )
        verified = payload.get("verified")
        if not isinstance(verified, bool):
            raise ApiError(
                code="validation_error",
                message="verified must be a boolean.",
                status_code=400,
                details={"fields": {"verified": "verified must be a boolean."}},
            )
        doctor = self._repository.get_doctor(doctor_id)
        if doctor is None:
            raise ApiError(
                code="doctor_not_found",
                message="The doctor was not found.",
                status_code=404,
            )
        doctor.is_verified = verified
        doctor.verified_at = datetime.now(timezone.utc) if verified else None
        doctor.verified_by_id = admin_id if verified else None
        return self._serialize_doctor(self._repository.save_doctor(doctor))

    @staticmethod
    def _serialize_doctor(doctor: User) -> dict[str, Any]:
        return {
            "id": doctor.id,
            "email": doctor.email,
            "is_verified": doctor.is_verified,
            "verified_at": doctor.verified_at.isoformat() if doctor.verified_at else None,
            "verified_by_id": doctor.verified_by_id,
            "created_at": doctor.created_at.isoformat(),
        }
