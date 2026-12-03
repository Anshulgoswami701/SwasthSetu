from datetime import datetime

from flask import Flask
from flask.testing import FlaskClient
from flask_jwt_extended import create_access_token

from app.extensions import db
from app.models import User, VitalRecord


def _create_token(app: Flask, email: str, role: str = "patient") -> str:
    user = User(email=email, role=role)
    user.set_password("a-strong-password")
    db.session.add(user)
    db.session.commit()
    with app.app_context():
        return create_access_token(identity=str(user.id))


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_patient_profile_read_update_and_validation(
    app: Flask,
    client: FlaskClient,
) -> None:
    token = _create_token(app, "profile@example.com")

    empty = client.get(
        "/api/v1/patients/me/profile",
        headers=_headers(token),
    )
    assert empty.status_code == 200
    assert empty.json["data"]["profile"] is None

    updated = client.patch(
        "/api/v1/patients/me/profile",
        headers=_headers(token),
        json={
            "full_name": "Patient One",
            "phone": "9876543210",
            "date_of_birth": "2000-01-15",
            "gender": "other",
            "blood_group": "O+",
        },
    )
    assert updated.status_code == 200
    assert updated.json["data"]["profile"]["full_name"] == "Patient One"
    assert updated.json["data"]["profile"]["date_of_birth"] == "2000-01-15"

    invalid = client.patch(
        "/api/v1/patients/me/profile",
        headers=_headers(token),
        json={"date_of_birth": "not-a-date"},
    )
    assert invalid.status_code == 400
    assert invalid.json["error"]["code"] == "validation_error"


def test_family_member_crud_for_owned_patient(
    app: Flask,
    client: FlaskClient,
) -> None:
    token = _create_token(app, "family@example.com")

    created = client.post(
        "/api/v1/patients/me/family-members",
        headers=_headers(token),
        json={
            "name": "Family Member",
            "relationship": "sibling",
            "date_of_birth": "2002-05-10",
        },
    )
    assert created.status_code == 201
    member_id = created.json["data"]["family_member"]["id"]

    listed = client.get(
        "/api/v1/patients/me/family-members",
        headers=_headers(token),
    )
    assert listed.status_code == 200
    assert len(listed.json["data"]["family_members"]) == 1

    updated = client.patch(
        f"/api/v1/patients/me/family-members/{member_id}",
        headers=_headers(token),
        json={"relationship": "brother", "blood_group": "A+"},
    )
    assert updated.status_code == 200
    assert updated.json["data"]["family_member"]["relationship"] == "brother"

    deleted = client.delete(
        f"/api/v1/patients/me/family-members/{member_id}",
        headers=_headers(token),
    )
    assert deleted.status_code == 200
    assert deleted.json["data"]["deleted"] is True

    missing = client.get(
        f"/api/v1/patients/me/family-members/{member_id}",
        headers=_headers(token),
    )
    assert missing.status_code == 404
    assert missing.json["error"]["code"] == "family_member_not_found"


def test_family_member_access_is_denied_across_patients(
    app: Flask,
    client: FlaskClient,
) -> None:
    owner_token = _create_token(app, "owner@example.com")
    other_token = _create_token(app, "other@example.com")

    created = client.post(
        "/api/v1/patients/me/family-members",
        headers=_headers(owner_token),
        json={"name": "Private Member", "relationship": "parent"},
    )
    member_id = created.json["data"]["family_member"]["id"]

    for method in ("get", "patch", "delete"):
        url = f"/api/v1/patients/me/family-members/{member_id}"
        if method == "patch":
            response = client.patch(
                url,
                headers=_headers(other_token),
                json={"relationship": "sibling"},
            )
        elif method == "delete":
            response = client.delete(url, headers=_headers(other_token))
        else:
            response = client.get(url, headers=_headers(other_token))
        assert response.status_code == 404
        assert response.json["error"]["code"] == "family_member_not_found"


def test_family_member_input_and_role_boundaries(
    app: Flask,
    client: FlaskClient,
) -> None:
    patient_token = _create_token(app, "bounded@example.com")
    missing = client.post(
        "/api/v1/patients/me/family-members",
        headers=_headers(patient_token),
        json={"name": "Member"},
    )
    assert missing.status_code == 400
    assert missing.json["error"]["code"] == "missing_required_fields"

    doctor_token = _create_token(app, "doctor-profile@example.com", role="doctor")
    forbidden = client.get(
        "/api/v1/patients/me/profile",
        headers=_headers(doctor_token),
    )
    assert forbidden.status_code == 403
    assert forbidden.json["error"]["code"] == "forbidden"


def test_family_member_with_health_records_cannot_be_deleted(
    app: Flask,
    client: FlaskClient,
) -> None:
    token = _create_token(app, "family-records@example.com")
    owner = db.session.scalar(
        db.select(User).where(User.email == "family-records@example.com")
    )
    created = client.post(
        "/api/v1/patients/me/family-members",
        headers=_headers(token),
        json={"name": "Synthetic Member", "relationship": "parent"},
    )
    member_id = created.json["data"]["family_member"]["id"]
    db.session.add(
        VitalRecord(
            user_id=owner.id,
            subject_member_id=member_id,
            vital_type="heart_rate",
            value=75,
            unit="bpm",
            measured_at=datetime(2026, 11, 20, 10, 0),
        )
    )
    db.session.commit()

    response = client.delete(
        f"/api/v1/patients/me/family-members/{member_id}",
        headers=_headers(token),
    )

    assert response.status_code == 409
    assert response.json["error"]["code"] == "family_member_has_health_records"
    assert client.get(
        f"/api/v1/patients/me/family-members/{member_id}",
        headers=_headers(token),
    ).status_code == 200
