from collections.abc import Callable
from functools import wraps
from typing import Any, TypeVar, cast

from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from app.models.user import User
from app.services.auth_service import AuthService
from app.utils.errors import ApiError

ViewFunction = TypeVar("ViewFunction", bound=Callable[..., Any])


def role_required(
    *allowed_roles: str,
    require_verified_doctor: bool = False,
):
    def decorator(view_function: ViewFunction) -> ViewFunction:
        @wraps(view_function)
        def wrapped(*args: Any, **kwargs: Any) -> Any:
            verify_jwt_in_request()
            try:
                user_id = int(get_jwt_identity())
            except (TypeError, ValueError):
                raise ApiError(
                    code="invalid_token_identity",
                    message="The access token identity is invalid.",
                    status_code=401,
                ) from None

            user: User | None = AuthService().get_active_user(user_id)
            if user is None:
                raise ApiError(
                    code="account_unavailable",
                    message="This account is unavailable.",
                    status_code=401,
                )
            if user.role not in allowed_roles:
                raise ApiError(
                    code="forbidden",
                    message="You do not have permission to access this resource.",
                    status_code=403,
                )
            if (
                require_verified_doctor
                and user.role == "doctor"
                and not user.is_verified
            ):
                raise ApiError(
                    code="doctor_verification_required",
                    message="An administrator must verify this doctor account first.",
                    status_code=403,
                )
            return view_function(*args, **kwargs)

        return cast(ViewFunction, wrapped)

    return decorator
