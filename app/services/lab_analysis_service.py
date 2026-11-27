import base64
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Protocol

from flask import current_app
from sqlalchemy import select

from app.extensions import db
from app.models.health import LabAnalysis, LabResult
from app.repositories.health_repository import HealthRepository
from app.utils.errors import ApiError


class LabAnalysisProvider(Protocol):
    def analyze(self, *, mime_type: str, content: bytes) -> str: ...


class GeminiLabAnalysisProvider:
    def analyze(self, *, mime_type: str, content: bytes) -> str:
        api_key = str(current_app.config.get("GEMINI_API_KEY", "")).strip()
        if not api_key:
            raise ApiError(
                code="analysis_provider_unconfigured",
                message="Lab analysis is unavailable because the provider is not configured.",
                status_code=503,
            )

        model = str(current_app.config.get("GEMINI_MODEL", "gemini-2.5-flash"))
        prompt = (
            "Extract lab report values into JSON only. Do not diagnose or prescribe. "
            "Return exactly this JSON shape: "
            '{"summary":"...","uncertainty":"...","safety_guidance":"...",'
            '"results":[{"name":"...","value":"...","unit":"...or null",'
            '"reference_range":"...or null","uncertain":"...or null"}]}. '
            "Include every result you can verify. Use cautious language and state "
            "that uncertainty is possible. Safety guidance must direct the user to consult a doctor."
        )
        body = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {
                            "inline_data": {
                                "mime_type": mime_type,
                                "data": base64.b64encode(content).decode("ascii"),
                            }
                        },
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0,
            },
        }
        encoded = json.dumps(body).encode("utf-8")
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{urllib.parse.quote(model, safe='')}:generateContent"
            f"?key={urllib.parse.quote(api_key, safe='')}"
        )
        request = urllib.request.Request(
            url,
            data=encoded,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            raise ApiError(
                code="analysis_provider_error",
                message="Lab analysis provider is unavailable. Try again later.",
                status_code=502,
            ) from error

        try:
            text = payload["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError) as error:
            raise ApiError(
                code="analysis_provider_error",
                message="Lab analysis provider returned an unreadable response.",
                status_code=502,
            ) from error
        return text


class LabAnalysisService:
    def __init__(
        self,
        *,
        repository: HealthRepository | None = None,
        provider: LabAnalysisProvider | None = None,
    ) -> None:
        self._repository = repository or HealthRepository()
        self._provider = provider or GeminiLabAnalysisProvider()

    def analyze_report(self, *, user_id: int, report_id: int) -> LabAnalysis:
        report = self._repository.get_report(user_id=user_id, report_id=report_id)
        if report is None:
            raise ApiError(
                code="health_report_not_found",
                message="The health report was not found.",
                status_code=404,
            )

        existing = db.session.scalar(
            select(LabAnalysis).where(
                LabAnalysis.report_id == report_id,
                LabAnalysis.user_id == user_id,
            )
        )
        if existing is not None:
            return existing

        path = Path(current_app.config["UPLOAD_FOLDER"]) / report.stored_filename
        if not path.is_file():
            raise ApiError(
                code="stored_report_not_found",
                message="The stored report was not found.",
                status_code=404,
            )
        try:
            content = path.read_bytes()
            raw_output = self._provider.analyze(
                mime_type=report.mime_type,
                content=content,
            )
            normalized = self._validate_output(raw_output)
        except ApiError:
            raise
        except Exception as error:
            raise ApiError(
                code="analysis_provider_error",
                message="Lab analysis could not be completed.",
                status_code=502,
            ) from error

        analysis = LabAnalysis(
            report_id=report.id,
            user_id=user_id,
            status="completed",
            summary=normalized["summary"],
            uncertainty=normalized["uncertainty"],
            safety_guidance=normalized["safety_guidance"],
        )
        db.session.add(analysis)
        db.session.flush()
        for item in normalized["results"]:
            db.session.add(
                LabResult(
                    analysis_id=analysis.id,
                    name=item["name"],
                    value=item["value"],
                    unit=item["unit"],
                    reference_range=item["reference_range"],
                    uncertainty=item["uncertain"],
                )
            )
        db.session.commit()
        return analysis

    def get_analysis(self, *, user_id: int, report_id: int) -> LabAnalysis:
        report = self._repository.get_report(user_id=user_id, report_id=report_id)
        if report is None:
            raise ApiError(
                code="health_report_not_found",
                message="The health report was not found.",
                status_code=404,
            )
        analysis = db.session.scalar(
            select(LabAnalysis).where(
                LabAnalysis.report_id == report_id,
                LabAnalysis.user_id == user_id,
            )
        )
        if analysis is None:
            raise ApiError(
                code="lab_analysis_not_found",
                message="Lab analysis has not been generated.",
                status_code=404,
            )
        return analysis

    def serialize_analysis(self, analysis: LabAnalysis) -> dict[str, Any]:
        results = db.session.scalars(
            select(LabResult)
            .where(LabResult.analysis_id == analysis.id)
            .order_by(LabResult.id)
        )
        data = analysis.to_dict()
        data["results"] = [result.to_dict() for result in results]
        return data

    @staticmethod
    def _validate_output(raw_output: str) -> dict[str, Any]:
        try:
            data = json.loads(raw_output)
        except json.JSONDecodeError as error:
            raise ApiError(
                code="invalid_model_output",
                message="The lab analysis provider returned invalid JSON.",
                status_code=502,
            ) from error

        if not isinstance(data, dict):
            raise LabAnalysisService._invalid_schema_error()
        for field in ("summary", "uncertainty", "safety_guidance"):
            value = data.get(field)
            if not isinstance(value, str) or not value.strip():
                raise LabAnalysisService._invalid_schema_error()
        guidance = data["safety_guidance"].strip().lower()
        if "doctor" not in guidance and "consult" not in guidance:
            raise LabAnalysisService._invalid_schema_error()
        results = data.get("results")
        if not isinstance(results, list):
            raise LabAnalysisService._invalid_schema_error()

        normalized_results: list[dict[str, Any]] = []
        for item in results:
            if not isinstance(item, dict):
                raise LabAnalysisService._invalid_schema_error()
            if set(item) != {
                "name",
                "value",
                "unit",
                "reference_range",
                "uncertain",
            }:
                raise LabAnalysisService._invalid_schema_error()
            name = item["name"]
            value = item["value"]
            if not isinstance(name, str) or not name.strip():
                raise LabAnalysisService._invalid_schema_error()
            if not isinstance(value, str) or not value.strip():
                raise LabAnalysisService._invalid_schema_error()
            for nullable_field in ("unit", "reference_range", "uncertain"):
                if item[nullable_field] is not None and not isinstance(
                    item[nullable_field],
                    str,
                ):
                    raise LabAnalysisService._invalid_schema_error()
            normalized_results.append(
                {
                    "name": name.strip(),
                    "value": value.strip(),
                    "unit": item["unit"].strip() if item["unit"] else None,
                    "reference_range": (
                        item["reference_range"].strip()
                        if item["reference_range"]
                        else None
                    ),
                    "uncertain": (
                        item["uncertain"].strip() if item["uncertain"] else None
                    ),
                }
            )

        return {
            "summary": data["summary"].strip(),
            "uncertainty": data["uncertainty"].strip(),
            "safety_guidance": data["safety_guidance"].strip(),
            "results": normalized_results,
        }

    @staticmethod
    def _invalid_schema_error() -> ApiError:
        return ApiError(
            code="invalid_model_output",
            message="The lab analysis provider returned a schema-invalid response.",
            status_code=502,
        )
