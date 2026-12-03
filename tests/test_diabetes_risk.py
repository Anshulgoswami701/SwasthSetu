from pathlib import Path

from flask import Flask
from flask.testing import FlaskClient
from flask_jwt_extended import create_access_token
import pytest

from app.extensions import db
from app.models import User


def _create_user(app: Flask, email: str, role: str) -> str:
    user = User(email=email, role=role)
    user.set_password("a-strong-password")
    db.session.add(user)
    db.session.commit()
    with app.app_context():
        return create_access_token(identity=str(user.id))


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _valid_payload() -> dict[str, int | bool]:
    payload: dict[str, int | bool] = {"age": 42}
    payload.update(
        {
            "polyuria": True,
            "polydipsia": True,
            "sudden_weight_loss": False,
            "weakness": True,
            "polyphagia": False,
            "genital_thrush": False,
            "visual_blurring": False,
            "itching": True,
            "irritability": False,
            "delayed_healing": False,
            "partial_paresis": False,
            "muscle_stiffness": True,
            "alopecia": False,
            "obesity": False,
        }
    )
    return payload


def test_patient_can_get_non_diagnostic_score_without_persisting(
    app: Flask,
    client: FlaskClient,
) -> None:
    token = _create_user(app, "risk-patient@example.com", "patient")
    app.config["DIABETES_RISK_MODEL_PATH"] = str(
        Path(__file__).parent.parent
        / "app"
        / "ml"
        / "artifacts"
        / "diabetes_risk.joblib"
    )

    response = client.post(
        "/api/v1/patients/me/diabetes-risk",
        headers=_headers(token),
        json=_valid_payload(),
    )

    assert response.status_code == 200
    assessment = response.json["data"]["assessment"]
    assert 0 <= assessment["model_score_percent"] <= 100
    assert assessment["assessment_saved"] is False
    assert "not a diagnosis" in assessment["guidance"]
    assert "not a probability" in assessment["disclaimer"]
    assert assessment["model"]["dataset_doi"] == "10.24432/C5VG8H"


def test_diabetes_risk_route_requires_patient_role(
    app: Flask,
    client: FlaskClient,
) -> None:
    doctor_token = _create_user(app, "risk-doctor@example.com", "doctor")

    unauthenticated = client.post(
        "/api/v1/patients/me/diabetes-risk",
        json=_valid_payload(),
    )
    forbidden = client.post(
        "/api/v1/patients/me/diabetes-risk",
        headers=_headers(doctor_token),
        json=_valid_payload(),
    )

    assert unauthenticated.status_code == 401
    assert forbidden.status_code == 403


@pytest.mark.parametrize(
    ("mutate", "expected_detail"),
    [
        (lambda payload: payload.pop("age"), "missing_fields"),
        (lambda payload: payload.update({"gender": "Female"}), "unexpected_fields"),
        (lambda payload: payload.update({"age": True}), "fields"),
        (lambda payload: payload.update({"age": 15}), "fields"),
        (lambda payload: payload.update({"polyuria": "yes"}), "fields"),
    ],
)
def test_diabetes_risk_rejects_invalid_input(
    app: Flask,
    client: FlaskClient,
    mutate,
    expected_detail: str,
) -> None:
    token = _create_user(app, "invalid-risk@example.com", "patient")
    payload = _valid_payload()
    mutate(payload)

    response = client.post(
        "/api/v1/patients/me/diabetes-risk",
        headers=_headers(token),
        json=payload,
    )

    assert response.status_code == 400
    assert response.json["success"] is False
    assert expected_detail in response.json["error"]["details"]


def test_diabetes_risk_reports_missing_model_explicitly(
    app: Flask,
    client: FlaskClient,
) -> None:
    token = _create_user(app, "missing-model@example.com", "patient")
    app.config["DIABETES_RISK_MODEL_PATH"] = str(
        app.config["UPLOAD_FOLDER"] + "/missing-model.joblib"
    )

    response = client.post(
        "/api/v1/patients/me/diabetes-risk",
        headers=_headers(token),
        json=_valid_payload(),
    )

    assert response.status_code == 503
    assert response.json["error"]["code"] == "risk_model_unavailable"
