from flask import Blueprint
from flask_jwt_extended import create_access_token, get_jwt_identity
from werkzeug.wrappers import Response

from app.services.auth_service import AuthService
from app.utils.auth import role_required
from app.utils.errors import ApiError
from app.utils.responses import success_response
from app.utils.validation import parse_json_object

auth_blueprint = Blueprint("auth", __name__)
auth_service = AuthService()


@auth_blueprint.post("/auth/register")
def register_patient() -> tuple[Response, int]:
    payload = parse_json_object(required_fields=("email", "password"))
    user = auth_service.register_patient(payload)
    return success_response({"user": user.to_public_dict()}, status_code=201)


@auth_blueprint.post("/auth/login")
def login() -> tuple[Response, int]:
    payload = parse_json_object(required_fields=("email", "password"))
    email = payload["email"]
    password = payload["password"]
    if not isinstance(email, str) or not isinstance(password, str):
        raise ApiError(
            code="validation_error",
            message="Email and password must be strings.",
            status_code=400,
        )

    user = auth_service.authenticate(email=email, password=password)
    token = create_access_token(identity=str(user.id))
    return success_response(
        {
            "access_token": token,
            "token_type": "Bearer",
            "user": user.to_public_dict(),
        }
    )


@auth_blueprint.get("/auth/me")
@role_required("patient", "doctor", "admin")
def current_user() -> tuple[Response, int]:
    user = auth_service.get_active_user(int(get_jwt_identity()))
    if user is None:
        raise ApiError(
            code="account_unavailable",
            message="This account is unavailable.",
            status_code=401,
        )
    return success_response({"user": user.to_public_dict()})
