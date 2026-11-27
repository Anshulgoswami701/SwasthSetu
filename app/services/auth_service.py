import re
from typing import Any

from app.models.user import User, UserRole
from app.repositories.user_repository import (
    UserAlreadyExistsError,
    UserRepository,
)
from app.utils.errors import ApiError

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PASSWORD_MIN_LENGTH = 12
PASSWORD_MAX_LENGTH = 128


class AuthService:
    def __init__(self, users: UserRepository | None = None) -> None:
        self._users = users or UserRepository()

    def register_patient(self, payload: dict[str, Any]) -> User:
        if "role" in payload:
            raise ApiError(
                code="role_not_allowed",
                message="Public registration is limited to patient accounts.",
                status_code=400,
            )
        unexpected_fields = set(payload) - {"email", "password"}
        if unexpected_fields:
            raise ApiError(
                code="unexpected_fields",
                message="The request contains unsupported fields.",
                status_code=400,
                details={"fields": sorted(unexpected_fields)},
            )
        self._validate_fields(payload)
        email = payload["email"].strip().lower()
        password = payload["password"]
        if self._users.get_by_email(email) is not None:
            raise self._duplicate_email_error()
        try:
            return self._users.create(
                email=email,
                password=password,
                role=UserRole.PATIENT.value,
            )
        except UserAlreadyExistsError:
            raise self._duplicate_email_error() from None

    def provision_user(self, *, email: str, password: str, role: str) -> User:
        if role not in {UserRole.DOCTOR.value, UserRole.ADMIN.value}:
            raise ValueError("Provisioned role must be doctor or admin.")
        normalized_email = email.strip().lower()
        self._validate_fields({"email": normalized_email, "password": password})
        if self._users.get_by_email(normalized_email) is not None:
            raise self._duplicate_email_error()
        try:
            return self._users.create(
                email=normalized_email,
                password=password,
                role=role,
            )
        except UserAlreadyExistsError:
            raise self._duplicate_email_error() from None

    def authenticate(self, *, email: str, password: str) -> User:
        normalized_email = email.strip().lower() if isinstance(email, str) else ""
        user = self._users.get_by_email(normalized_email)
        if user is None or not user.is_active or not user.check_password(password):
            raise ApiError(
                code="invalid_credentials",
                message="Email or password is incorrect.",
                status_code=401,
            )
        return user

    def get_active_user(self, user_id: int) -> User | None:
        user = self._users.get_by_id(user_id)
        if user is None or not user.is_active:
            return None
        return user

    @staticmethod
    def _validate_fields(payload: dict[str, Any]) -> None:
        email = payload.get("email")
        password = payload.get("password")
        errors: dict[str, str] = {}
        if not isinstance(email, str) or not EMAIL_PATTERN.fullmatch(email.strip()):
            errors["email"] = "Enter a valid email address."
        elif len(email.strip()) > 254:
            errors["email"] = "Email must be 254 characters or fewer."
        if not isinstance(password, str) or not (
            PASSWORD_MIN_LENGTH <= len(password) <= PASSWORD_MAX_LENGTH
        ):
            errors["password"] = (
                f"Password must be between {PASSWORD_MIN_LENGTH} "
                f"and {PASSWORD_MAX_LENGTH} characters."
            )
        if errors:
            raise ApiError(
                code="validation_error",
                message="One or more fields are invalid.",
                status_code=400,
                details={"fields": errors},
            )

    @staticmethod
    def _duplicate_email_error() -> ApiError:
        return ApiError(
            code="email_already_registered",
            message="An account with this email already exists.",
            status_code=409,
        )
