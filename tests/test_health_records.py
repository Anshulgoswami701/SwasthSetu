from io import BytesIO

from flask import Flask
from flask.testing import FlaskClient
from flask_jwt_extended import create_access_token

from app.extensions import db
from app.models import FamilyMember, User


def _create_patient(app: Flask, email: str) -> str:
    user = User(email=email, role="patient")
    user.set_password("a-strong-password")
    db.session.add(user)
    db.session.commit()
    with app.app_context():
        return create_access_token(identity=str(user.id))


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_report_upload_list_download_and_delete(
    app: Flask,
    client: FlaskClient,
) -> None:
    token = _create_patient(app, "reports@example.com")
    uploaded = client.post(
        "/api/v1/patients/me/reports",
        headers=_headers(token),
        data={
            "title": "Blood Report",
            "report_type": "lab",
            "report_date": "2026-11-20",
            "file": (BytesIO(b"%PDF-1.4 test report"), "blood-report.pdf"),
        },
        content_type="multipart/form-data",
    )
    assert uploaded.status_code == 201
    report = uploaded.json["data"]["report"]
    assert report["original_filename"] == "blood-report.pdf"
    assert "stored_filename" not in report

    listed = client.get(
        "/api/v1/patients/me/reports",
        headers=_headers(token),
    )
    assert listed.status_code == 200
    assert len(listed.json["data"]["reports"]) == 1

    downloaded = client.get(
        f"/api/v1/patients/me/reports/{report['id']}/download",
        headers=_headers(token),
    )
    assert downloaded.status_code == 200
    assert downloaded.data.startswith(b"%PDF")
    downloaded.close()

    deleted = client.delete(
        f"/api/v1/patients/me/reports/{report['id']}",
        headers=_headers(token),
    )
    assert deleted.status_code == 200
    assert deleted.json["data"]["deleted"] is True


def test_report_rejects_invalid_file_and_family_subject_must_be_owned(
    app: Flask,
    client: FlaskClient,
) -> None:
    owner_token = _create_patient(app, "owner-record@example.com")
    other_token = _create_patient(app, "other-record@example.com")

    invalid = client.post(
        "/api/v1/patients/me/reports",
        headers=_headers(owner_token),
        data={
            "title": "Text Report",
            "report_type": "lab",
            "report_date": "2026-11-20",
            "file": (BytesIO(b"plain text"), "report.txt"),
        },
        content_type="multipart/form-data",
    )
    assert invalid.status_code == 400
    assert invalid.json["error"]["code"] == "validation_error"

    family_member = FamilyMember(
        user_id=db.session.scalar(db.select(User).where(User.email == "owner-record@example.com")).id,
        name="Owner Family",
        relationship="parent",
    )
    db.session.add(family_member)
    db.session.commit()

    denied = client.post(
        "/api/v1/patients/me/reports",
        headers=_headers(other_token),
        data={
            "title": "Cross Patient Report",
            "report_type": "lab",
            "report_date": "2026-11-20",
            "subject_member_id": str(family_member.id),
            "file": (BytesIO(b"%PDF-1.4"), "cross.pdf"),
        },
        content_type="multipart/form-data",
    )
    assert denied.status_code == 404
    assert denied.json["error"]["code"] == "family_member_not_found"


def test_report_download_is_owned_by_uploading_patient(
    app: Flask,
    client: FlaskClient,
) -> None:
    owner_token = _create_patient(app, "report-owner@example.com")
    other_token = _create_patient(app, "report-other@example.com")
    uploaded = client.post(
        "/api/v1/patients/me/reports",
        headers=_headers(owner_token),
        data={
            "title": "Private Report",
            "report_type": "lab",
            "report_date": "2026-11-20",
            "file": (BytesIO(b"%PDF-1.4 private"), "private.pdf"),
        },
        content_type="multipart/form-data",
    )
    report_id = uploaded.json["data"]["report"]["id"]

    denied = client.get(
        f"/api/v1/patients/me/reports/{report_id}/download",
        headers=_headers(other_token),
    )
    assert denied.status_code == 404
    assert denied.json["error"]["code"] == "health_report_not_found"


def test_vitals_validation_empty_timeline_and_ordering(
    app: Flask,
    client: FlaskClient,
) -> None:
    token = _create_patient(app, "vitals@example.com")

    invalid = client.post(
        "/api/v1/patients/me/vitals",
        headers=_headers(token),
        json={
            "vital_type": "heart_rate",
            "value": 300,
            "unit": "bpm",
            "measured_at": "2026-11-20T10:00:00",
        },
    )
    assert invalid.status_code == 400
    assert invalid.json["error"]["code"] == "validation_error"

    created = client.post(
        "/api/v1/patients/me/vitals",
        headers=_headers(token),
        json={
            "vital_type": "weight",
            "value": 68.5,
            "unit": "kg",
            "measured_at": "2026-11-20T10:00:00",
        },
    )
    assert created.status_code == 201

    timeline = client.get(
        "/api/v1/patients/me/timeline",
        headers=_headers(token),
    )
    assert timeline.status_code == 200
    assert timeline.json["data"]["timeline"][0]["kind"] == "vital"
    assert timeline.json["data"]["timeline"][0]["record"]["value"] == 68.5


def test_timeline_returns_empty_list_for_new_patient(
    app: Flask,
    client: FlaskClient,
) -> None:
    token = _create_patient(app, "empty-timeline@example.com")
    response = client.get(
        "/api/v1/patients/me/timeline",
        headers=_headers(token),
    )
    assert response.status_code == 200
    assert response.json["data"]["timeline"] == []
