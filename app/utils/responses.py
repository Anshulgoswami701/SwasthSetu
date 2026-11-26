from typing import Any

from flask import Response, jsonify


def success_response(data: Any, *, status_code: int = 200) -> tuple[Response, int]:
    return (
        jsonify({"success": True, "data": data, "error": None}),
        status_code,
    )


def error_response(
    *,
    code: str,
    message: str,
    status_code: int,
    details: Any = None,
) -> tuple[Response, int]:
    error: dict[str, Any] = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    return (
        jsonify({"success": False, "data": None, "error": error}),
        status_code,
    )
