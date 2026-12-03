from __future__ import annotations

import logging
import math
import pickle
from pathlib import Path
from typing import Any

import joblib
from flask import current_app
from xgboost.core import XGBoostError

from app.ml.diabetes_risk import API_FEATURES, API_TO_DATASET_FEATURE
from app.utils.errors import ApiError

logger = logging.getLogger(__name__)


class DiabetesRiskService:
    def __init__(self) -> None:
        self._artifact_path: Path | None = None
        self._artifact: dict[str, Any] | None = None

    def assess(self, payload: dict[str, Any]) -> dict[str, Any]:
        features = self._validate_payload(payload)
        artifact = self._load_artifact()
        try:
            score = float(artifact["model"].predict_proba([features])[0][1])
        except (
            AttributeError,
            IndexError,
            TypeError,
            ValueError,
            XGBoostError,
        ):
            logger.exception("Diabetes risk model prediction failed.")
            raise ApiError(
                code="risk_model_unavailable",
                message="The diabetes risk model could not produce a score.",
                status_code=503,
            ) from None
        if not math.isfinite(score) or not 0 <= score <= 1:
            logger.error("Diabetes risk model returned an invalid score.")
            raise ApiError(
                code="risk_model_unavailable",
                message="The diabetes risk model returned an invalid score.",
                status_code=503,
            )
        metadata = artifact["metadata"]
        return {
            "model_score_percent": round(score * 100, 1),
            "guidance": (
                "This result is not a diagnosis. If you have health concerns "
                "or symptoms, please speak with a licensed healthcare "
                "professional about appropriate screening."
            ),
            "disclaimer": (
                "The score is an uncalibrated model output learned from a "
                "small survey dataset; it is not a probability of having "
                "diabetes and must not guide treatment."
            ),
            "assessment_saved": False,
            "model": {
                "dataset": metadata["dataset"],
                "dataset_doi": metadata["dataset_doi"],
                "limitations": metadata["limitations"],
            },
        }

    @staticmethod
    def _validate_payload(payload: dict[str, Any]) -> dict[str, int | str]:
        supplied = set(payload)
        expected = set(API_FEATURES)
        missing = sorted(expected - supplied)
        unexpected = sorted(supplied - expected)
        if missing or unexpected:
            raise ApiError(
                code="validation_error",
                message="Provide exactly the supported diabetes risk fields.",
                status_code=400,
                details={
                    "missing_fields": missing,
                    "unexpected_fields": unexpected,
                },
            )

        age = payload["age"]
        if isinstance(age, bool) or not isinstance(age, int) or not 16 <= age <= 90:
            raise ApiError(
                code="validation_error",
                message="Age must be a whole number between 16 and 90.",
                status_code=400,
                details={"fields": {"age": "Must be an integer from 16 to 90."}},
            )

        features: dict[str, int | str] = {"Age": age}
        invalid_responses: list[str] = []
        for field, dataset_field in API_TO_DATASET_FEATURE.items():
            value = payload[field]
            if not isinstance(value, bool):
                invalid_responses.append(field)
            else:
                features[dataset_field] = "Yes" if value else "No"
        if invalid_responses:
            raise ApiError(
                code="validation_error",
                message="Symptom fields must be true or false.",
                status_code=400,
                details={"fields": invalid_responses},
            )
        return features

    def _load_artifact(self) -> dict[str, Any]:
        path = Path(current_app.config["DIABETES_RISK_MODEL_PATH"])
        if self._artifact is not None and self._artifact_path == path:
            return self._artifact
        try:
            artifact = joblib.load(path)
        except FileNotFoundError:
            logger.error("Diabetes risk model artifact is missing: %s", path)
            raise ApiError(
                code="risk_model_unavailable",
                message="The diabetes risk model is not installed.",
                status_code=503,
            ) from None
        except (
            AttributeError,
            EOFError,
            ImportError,
            OSError,
            pickle.UnpicklingError,
            TypeError,
            ValueError,
        ):
            logger.exception("Diabetes risk model artifact could not be loaded.")
            raise ApiError(
                code="risk_model_unavailable",
                message="The diabetes risk model could not be loaded.",
                status_code=503,
            ) from None

        if (
            not isinstance(artifact, dict)
            or "model" not in artifact
            or not isinstance(artifact.get("metadata"), dict)
            or not callable(getattr(artifact.get("model"), "predict_proba", None))
            or not isinstance(artifact["metadata"].get("dataset"), str)
            or not isinstance(artifact["metadata"].get("dataset_doi"), str)
            or not isinstance(artifact["metadata"].get("evaluation"), dict)
            or not isinstance(artifact["metadata"].get("limitations"), list)
        ):
            logger.error("Diabetes risk model artifact has an invalid structure.")
            raise ApiError(
                code="risk_model_unavailable",
                message="The diabetes risk model artifact is invalid.",
                status_code=503,
            )
        self._artifact = artifact
        self._artifact_path = path
        return artifact
