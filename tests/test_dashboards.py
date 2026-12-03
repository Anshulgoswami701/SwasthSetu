from datetime import date, datetime, timedelta

from flask import Flask
from flask.testing import FlaskClient
from flask_jwt_extended import create_access_token

from app.extensions import db
from app.models import FamilyMember, HealthReport, PatientProfile, User, VitalRecord


def _create_user(
    app: Flask,
    email: str,
    role: str,
    *,
    verified: bool = False,
) -> tuple[int, str]:
    user = User(email=email, role=role, is_verified=verified)
    user.set_password("a-strong-password")
    db.session.add(user)
    db.session.commit()
    with app.app_context():
        token = create_access_token(identity=str(user.id))
    return user.id, token


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _book_today_appointment(
    client: FlaskClient,
    doctor_token: str,
    patient_token: str,
    *,
    start_time: str,
) -> int:
    start_hour, start_minute = (int(value) for value in start_time.split(":"))
    end = datetime.combine(
        date.today(),
        datetime.min.time(),
    ) + timedelta(hours=start_hour, minutes=start_minute + 30)
    end_time = end.strftime("%H:%M")
    availability = client.post(
        "/api/v1/appointments/doctor/availability",
        headers=_headers(doctor_token),
        json={
            "available_date": date.today().isoformat(),
            "start_time": start_time,
            "end_time": end_time,
            "slot_duration_minutes": 30,
        },
    )
    assert availability.status_code == 201, availability.json
    slot_id = availability.json["data"]["slots"][0]["id"]
    response = client.post(
        "/api/v1/appointments",
        headers=_headers(patient_token),
        json={"slot_id": slot_id},
    )
    assert response.status_code == 201, response.json
    return response.json["data"]["appointment"]["id"]


def test_admin_verification_gates_doctor_tools_and_reports_monitoring(
    app: Flask,
    client: FlaskClient,
) -> None:
    admin_id, admin_token = _create_user(app, "phase8-admin@example.com", "admin")
    doctor_id, doctor_token = _create_user(
        app,
        "phase8-doctor@example.com",
        "doctor",
    )
    _, patient_token = _create_user(app, "phase8-patient@example.com", "patient")

    pending = client.post(
        "/api/v1/appointments/doctor/availability",
        headers=_headers(doctor_token),
        json={
            "available_date": "2027-01-20",
            "start_time": "09:00",
            "end_time": "09:30",
            "slot_duration_minutes": 30,
        },
    )
    assert pending.status_code == 403
    assert pending.json["error"]["code"] == "doctor_verification_required"
    identity = client.get(
        "/api/v1/auth/me",
        headers=_headers(doctor_token),
    )
    assert identity.status_code == 200
    assert identity.json["data"]["user"]["is_verified"] is False

    doctors = client.get(
        "/api/v1/admin/doctors",
        headers=_headers(admin_token),
    )
    assert doctors.status_code == 200
    doctor_data = next(
        doctor
        for doctor in doctors.json["data"]["doctors"]
        if doctor["id"] == doctor_id
    )
    assert doctor_data["is_verified"] is False

    invalid = client.patch(
        f"/api/v1/admin/doctors/{doctor_id}/verification",
        headers=_headers(admin_token),
        json={"verified": "yes"},
    )
    assert invalid.status_code == 400
    forbidden_verification = client.patch(
        f"/api/v1/admin/doctors/{doctor_id}/verification",
        headers=_headers(patient_token),
        json={"verified": True},
    )
    assert forbidden_verification.status_code == 403

    verified = client.patch(
        f"/api/v1/admin/doctors/{doctor_id}/verification",
        headers=_headers(admin_token),
        json={"verified": True},
    )
    assert verified.status_code == 200
    assert verified.json["data"]["doctor"]["is_verified"] is True
    assert verified.json["data"]["doctor"]["verified_by_id"] == admin_id
    assert verified.json["data"]["doctor"]["verified_at"] is not None

    available = client.post(
        "/api/v1/appointments/doctor/availability",
        headers=_headers(doctor_token),
        json={
            "available_date": "2027-01-20",
            "start_time": "09:00",
            "end_time": "09:30",
            "slot_duration_minutes": 30,
        },
    )
    assert available.status_code == 201
    slot_id = available.json["data"]["slots"][0]["id"]

    dashboard = client.get(
        "/api/v1/admin/dashboard",
        headers=_headers(admin_token),
    )
    assert dashboard.status_code == 200
    assert dashboard.json["data"]["dashboard"]["doctors"] == 1
    assert dashboard.json["data"]["dashboard"]["verified_doctors"] == 1
    assert dashboard.json["data"]["dashboard"]["pending_doctor_verifications"] == 0

    forbidden = client.get(
        "/api/v1/admin/dashboard",
        headers=_headers(patient_token),
    )
    assert forbidden.status_code == 403

    unverified = client.patch(
        f"/api/v1/admin/doctors/{doctor_id}/verification",
        headers=_headers(admin_token),
        json={"verified": False},
    )
    assert unverified.status_code == 200
    assert unverified.json["data"]["doctor"]["verified_at"] is None
    hidden_slots = client.get(
        "/api/v1/appointments/slots",
        headers=_headers(patient_token),
        query_string={"doctor_id": doctor_id, "date": "2027-01-20"},
    )
    assert hidden_slots.status_code == 200
    assert hidden_slots.json["data"]["slots"] == []
    blocked_booking = client.post(
        "/api/v1/appointments",
        headers=_headers(patient_token),
        json={"slot_id": slot_id},
    )
    assert blocked_booking.status_code == 409

    blocked_again = client.post(
        "/api/v1/appointments/doctor/availability",
        headers=_headers(doctor_token),
        json={
            "available_date": "2027-01-21",
            "start_time": "09:00",
            "end_time": "09:30",
            "slot_duration_minutes": 30,
        },
    )
    assert blocked_again.status_code == 403
    pending_dashboard = client.get(
        "/api/v1/doctors/me/dashboard",
        headers=_headers(doctor_token),
    )
    assert pending_dashboard.status_code == 403


def test_doctor_dashboard_and_patient_history_are_scoped_to_care_context(
    app: Flask,
    client: FlaskClient,
) -> None:
    doctor_id, doctor_token = _create_user(
        app,
        "history-doctor@example.com",
        "doctor",
        verified=True,
    )
    other_doctor_id, other_doctor_token = _create_user(
        app,
        "history-other-doctor@example.com",
        "doctor",
        verified=True,
    )
    patient_id, patient_token = _create_user(
        app,
        "history-patient@example.com",
        "patient",
    )
    _, other_patient_token = _create_user(
        app,
        "history-other-patient@example.com",
        "patient",
    )

    appointment_id = _book_today_appointment(
        client,
        doctor_token,
        patient_token,
        start_time="10:00",
    )
    _book_today_appointment(
        client,
        other_doctor_token,
        other_patient_token,
        start_time="11:00",
    )
    tomorrow = date.today() + timedelta(days=1)
    future_availability = client.post(
        "/api/v1/appointments/doctor/availability",
        headers=_headers(doctor_token),
        json={
            "available_date": tomorrow.isoformat(),
            "start_time": "14:00",
            "end_time": "14:30",
            "slot_duration_minutes": 30,
        },
    )
    assert future_availability.status_code == 201
    future_booking = client.post(
        "/api/v1/appointments",
        headers=_headers(patient_token),
        json={"slot_id": future_availability.json["data"]["slots"][0]["id"]},
    )
    assert future_booking.status_code == 201

    profile = PatientProfile(user_id=patient_id, full_name="Care Patient")
    family_member = FamilyMember(
        user_id=patient_id,
        name="Family Record",
        relationship="parent",
    )
    db.session.add_all([profile, family_member])
    db.session.flush()
    db.session.add_all(
        [
            HealthReport(
                user_id=patient_id,
                title="Patient lab report",
                report_type="lab",
                report_date=date.today(),
                original_filename="patient.pdf",
                stored_filename="patient-stored.pdf",
                mime_type="application/pdf",
                file_size=20,
            ),
            HealthReport(
                user_id=patient_id,
                subject_member_id=family_member.id,
                title="Family lab report",
                report_type="lab",
                report_date=date.today(),
                original_filename="family.pdf",
                stored_filename="family-stored.pdf",
                mime_type="application/pdf",
                file_size=20,
            ),
            VitalRecord(
                user_id=patient_id,
                vital_type="heart_rate",
                value=72,
                unit="bpm",
                measured_at=datetime.now(),
            ),
            VitalRecord(
                user_id=patient_id,
                subject_member_id=family_member.id,
                vital_type="heart_rate",
                value=80,
                unit="bpm",
                measured_at=datetime.now(),
            ),
        ]
    )
    db.session.commit()

    dashboard = client.get(
        "/api/v1/doctors/me/dashboard",
        headers=_headers(doctor_token),
    )
    assert dashboard.status_code == 200
    appointments = dashboard.json["data"]["dashboard"]["appointments"]
    assert len(appointments) == 1
    assert appointments[0]["id"] == appointment_id
    assert appointments[0]["patient"]["display_name"] == "Care Patient"

    history = client.get(
        f"/api/v1/doctors/me/appointments/{appointment_id}/patient-history",
        headers=_headers(doctor_token),
    )
    assert history.status_code == 200
    patient_history = history.json["data"]["history"]
    assert patient_history["patient"]["id"] == patient_id
    assert len(patient_history["health_history"]["reports"]) == 1
    assert patient_history["health_history"]["reports"][0]["title"] == (
        "Patient lab report"
    )
    assert len(patient_history["health_history"]["vitals"]) == 1

    other_doctor_history = client.get(
        f"/api/v1/doctors/me/appointments/{appointment_id}/patient-history",
        headers=_headers(other_doctor_token),
    )
    assert other_doctor_history.status_code == 404

    patient_forbidden = client.get(
        "/api/v1/doctors/me/dashboard",
        headers=_headers(patient_token),
    )
    assert patient_forbidden.status_code == 403
    assert doctor_id != other_doctor_id
