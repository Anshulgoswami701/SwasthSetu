from datetime import date
from io import BytesIO
import json

import pytest
from flask import Flask
from flask.testing import FlaskClient
from flask_jwt_extended import create_access_token

from app.api.prescriptions import prescription_service
from app.extensions import db
from app.models import (
    FamilyMember,
    PrescriptionDraftItem,
    PrescriptionRecord,
    User,
)


class _ValidPrescriptionProvider:
    def extract(self, *, mime_type: str, content: bytes) -> str:
        return json.dumps(
            {
                "medicines": [
                    {
                        "medicine": "Amoxicillin",
                        "dose": "500 mg",
                        "frequency": "Twice daily",
                    }
                ]
            }
        )


class _InvalidPrescriptionProvider:
    def extract(self, *, mime_type: str, content: bytes) -> str:
        return json.dumps(
            {
                "medicines": [
                    {
                        "medicine": "Amoxicillin",
                        "dose": "",
                        "frequency": "Twice daily",
                    }
                ]
            }
        )


def _create_user(app: Flask, email: str, role: str) -> tuple[int, str]:
    user = User(email=email, role=role, is_verified=(role == "doctor"))
    user.set_password("a-strong-password")
    db.session.add(user)
    db.session.commit()
    with app.app_context():
        token = create_access_token(identity=str(user.id))
    return user.id, token


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _upload_prescription_image(client: FlaskClient, token: str) -> int:
    response = client.post(
        "/api/v1/patients/me/reports",
        headers=_headers(token),
        data={
            "title": "Clinic prescription",
            "report_type": "prescription",
            "report_date": "2026-11-30",
            "file": (BytesIO(b"\x89PNG\r\n\x1a\nprescription"), "rx.png"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 201, response.json
    return response.json["data"]["report"]["id"]


def _book_appointment(
    client: FlaskClient,
    doctor_token: str,
    patient_token: str,
    *,
    date: str = "2027-01-10",
) -> int:
    availability = client.post(
        "/api/v1/appointments/doctor/availability",
        headers=_headers(doctor_token),
        json={
            "available_date": date,
            "start_time": "09:00",
            "end_time": "10:00",
            "slot_duration_minutes": 30,
        },
    )
    assert availability.status_code == 201, availability.json
    slot_id = availability.json["data"]["slots"][0]["id"]
    booked = client.post(
        "/api/v1/appointments",
        headers=_headers(patient_token),
        json={"slot_id": slot_id},
    )
    assert booked.status_code == 201, booked.json
    return booked.json["data"]["appointment"]["id"]


def test_extraction_returns_editable_draft_not_issued_prescription(
    app: Flask,
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, patient_token = _create_user(app, "rx-draft@example.com", "patient")
    monkeypatch.setattr(
        prescription_service,
        "_provider",
        _ValidPrescriptionProvider(),
    )
    report_id = _upload_prescription_image(client, patient_token)

    extracted = client.post(
        f"/api/v1/patients/me/reports/{report_id}/prescription-extraction",
        headers=_headers(patient_token),
    )
    assert extracted.status_code == 201, extracted.json
    draft = extracted.json["data"]["prescription"]
    assert draft["status"] == "extracted_draft"
    assert draft["prescription_type"] == "extracted_draft"
    assert draft["doctor_issued"] is False
    assert draft["requires_review"] is True
    assert draft["medicines"][0]["medicine"] == "Amoxicillin"

    updated = client.patch(
        f"/api/v1/patients/me/prescription-drafts/{draft['id']}",
        headers=_headers(patient_token),
        json={
            "medicines": [
                {
                    "medicine": "Amoxicillin",
                    "dose": "250 mg",
                    "frequency": "Once daily",
                }
            ]
        },
    )
    assert updated.status_code == 200, updated.json
    reviewed_draft = updated.json["data"]["prescription"]
    assert reviewed_draft["status"] == "extracted_draft"
    assert reviewed_draft["doctor_issued"] is False
    assert reviewed_draft["medicines"][0]["dose"] == "250 mg"

    fetched = client.get(
        f"/api/v1/patients/me/reports/{report_id}/prescription-extraction",
        headers=_headers(patient_token),
    )
    assert fetched.status_code == 200
    assert fetched.json["data"]["prescription"]["medicines"][0]["frequency"] == (
        "Once daily"
    )


def test_extraction_rejects_missing_medicine_fields(
    app: Flask,
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, patient_token = _create_user(app, "rx-invalid@example.com", "patient")
    monkeypatch.setattr(
        prescription_service,
        "_provider",
        _InvalidPrescriptionProvider(),
    )
    report_id = _upload_prescription_image(client, patient_token)

    response = client.post(
        f"/api/v1/patients/me/reports/{report_id}/prescription-extraction",
        headers=_headers(patient_token),
    )

    assert response.status_code == 502
    assert response.json["error"]["code"] == "invalid_prescription_output"


def test_patient_draft_list_is_owned_and_marked_unissued(
    app: Flask,
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    patient_id, patient_token = _create_user(
        app,
        "draft-list-patient@example.com",
        "patient",
    )
    _, other_patient_token = _create_user(
        app,
        "draft-list-other@example.com",
        "patient",
    )
    _, doctor_token = _create_user(app, "draft-list-doctor@example.com", "doctor")
    monkeypatch.setattr(
        prescription_service,
        "_provider",
        _ValidPrescriptionProvider(),
    )
    report_id = _upload_prescription_image(client, patient_token)

    created = client.post(
        f"/api/v1/patients/me/reports/{report_id}/prescription-extraction",
        headers=_headers(patient_token),
    )
    assert created.status_code == 201
    family_member = FamilyMember(
        user_id=patient_id,
        name="Synthetic family member",
        relationship="parent",
    )
    db.session.add(family_member)
    db.session.flush()
    family_draft = PrescriptionRecord(
        user_id=patient_id,
        subject_member_id=family_member.id,
        title="Family prescription draft",
        prescription_date=date(2026, 11, 30),
        status="extracted_draft",
    )
    db.session.add(family_draft)
    db.session.flush()
    db.session.add(
        PrescriptionDraftItem(
            prescription_record_id=family_draft.id,
            medicine="Family medicine",
            dose="2 mg",
            frequency="Once daily",
        )
    )
    db.session.commit()

    response = client.get(
        "/api/v1/patients/me/prescription-drafts",
        headers=_headers(patient_token),
    )
    assert response.status_code == 200
    drafts = response.json["data"]["prescription_drafts"]
    assert len(drafts) == 1
    assert drafts[0]["id"] == created.json["data"]["prescription"]["id"]
    assert drafts[0]["prescription_type"] == "extracted_draft"
    assert drafts[0]["doctor_issued"] is False
    assert drafts[0]["requires_review"] is True
    assert drafts[0]["medicines"][0]["medicine"] == "Amoxicillin"

    other_patient = client.get(
        "/api/v1/patients/me/prescription-drafts",
        headers=_headers(other_patient_token),
    )
    assert other_patient.status_code == 200
    assert other_patient.json["data"]["prescription_drafts"] == []

    forbidden = client.get(
        "/api/v1/patients/me/prescription-drafts",
        headers=_headers(doctor_token),
    )
    assert forbidden.status_code == 403


def test_electronic_prescriptions_are_issued_and_scoped_to_appointment_owners(
    app: Flask,
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    doctor_id, doctor_token = _create_user(app, "rx-doctor@example.com", "doctor")
    _, other_doctor_token = _create_user(app, "rx-other-doctor@example.com", "doctor")
    _, patient_token = _create_user(app, "rx-patient@example.com", "patient")
    _, other_patient_token = _create_user(app, "rx-other-patient@example.com", "patient")
    appointment_id = _book_appointment(
        client,
        doctor_token,
        patient_token,
    )
    monkeypatch.setattr(
        prescription_service,
        "_provider",
        _ValidPrescriptionProvider(),
    )
    report_id = _upload_prescription_image(client, patient_token)
    extraction = client.post(
        f"/api/v1/patients/me/reports/{report_id}/prescription-extraction",
        headers=_headers(patient_token),
    )
    draft_id = extraction.json["data"]["prescription"]["id"]
    payload = {
        "source_draft_id": draft_id,
        "medicines": [
            {
                "medicine": "Amoxicillin",
                "dose": "500 mg",
                "frequency": "Twice daily",
            }
        ],
    }

    patient_create = client.post(
        f"/api/v1/doctors/me/appointments/{appointment_id}/prescriptions",
        headers=_headers(patient_token),
        json=payload,
    )
    assert patient_create.status_code == 403

    other_doctor_create = client.post(
        f"/api/v1/doctors/me/appointments/{appointment_id}/prescriptions",
        headers=_headers(other_doctor_token),
        json=payload,
    )
    assert other_doctor_create.status_code == 404

    invalid_medicine = client.post(
        f"/api/v1/doctors/me/appointments/{appointment_id}/prescriptions",
        headers=_headers(doctor_token),
        json={"medicines": [{"medicine": "Amoxicillin", "dose": "", "frequency": "Daily"}]},
    )
    assert invalid_medicine.status_code == 400
    assert invalid_medicine.json["error"]["code"] == "validation_error"

    issued = client.post(
        f"/api/v1/doctors/me/appointments/{appointment_id}/prescriptions",
        headers=_headers(doctor_token),
        json=payload,
    )
    assert issued.status_code == 201, issued.json
    prescription = issued.json["data"]["prescription"]
    assert prescription["status"] == "issued"
    assert prescription["prescription_type"] == "doctor_issued"
    assert prescription["doctor_issued"] is True
    assert prescription["requires_review"] is False
    assert prescription["source_draft_id"] == draft_id

    patient_read = client.get(
        f"/api/v1/patients/me/prescriptions/{prescription['id']}",
        headers=_headers(patient_token),
    )
    assert patient_read.status_code == 200
    assert patient_read.json["data"]["prescription"]["appointment_id"] == appointment_id
    patient_list = client.get(
        "/api/v1/patients/me/prescriptions",
        headers=_headers(patient_token),
    )
    assert [
        item["id"] for item in patient_list.json["data"]["prescriptions"]
    ] == [prescription["id"]]

    other_patient_read = client.get(
        f"/api/v1/patients/me/prescriptions/{prescription['id']}",
        headers=_headers(other_patient_token),
    )
    assert other_patient_read.status_code == 404
    other_patient_list = client.get(
        "/api/v1/patients/me/prescriptions",
        headers=_headers(other_patient_token),
    )
    assert other_patient_list.status_code == 200
    assert other_patient_list.json["data"]["prescriptions"] == []

    other_doctor_read = client.get(
        f"/api/v1/doctors/me/prescriptions/{prescription['id']}",
        headers=_headers(other_doctor_token),
    )
    assert other_doctor_read.status_code == 404

    doctor_list = client.get(
        "/api/v1/doctors/me/prescriptions",
        headers=_headers(doctor_token),
    )
    assert [item["id"] for item in doctor_list.json["data"]["prescriptions"]] == [
        prescription["id"]
    ]
