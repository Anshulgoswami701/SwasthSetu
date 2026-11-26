from typing import Any

from flask import request

from app.utils.errors import ApiError


def parse_json_object(*, required_fields: tuple[str, ...] = ()) -> dict[str, Any]:
    if not request.is_json:
        raise ApiError(
            code="invalid_content_type",
            message="Content-Type must be application/json.",
            status_code=415,
        )

    payload = request.get_json()
    if not isinstance(payload, dict):
        raise ApiError(
            code="invalid_json_body",
            message="The JSON request body must be an object.",
            status_code=400,
        )

    missing_fields = [
        field for field in required_fields if field not in payload
    ]
    if missing_fields:
        raise ApiError(
            code="missing_required_fields",
            message="One or more required fields are missing.",
            status_code=400,
            details={"fields": missing_fields},
        )

    return payload
