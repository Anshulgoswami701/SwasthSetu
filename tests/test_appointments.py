from flask import Flask
from flask.testing import FlaskClient
from flask_jwt_extended import create_access_token

from app.extensions import db
from app.models import User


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


def test_doctor_availability_generates_deterministic_slots(
    app: Flask,
    client: FlaskClient,
) -> None:
    doctor_id, doctor_token = _create_user(app, "doctor-slots@example.com", "doctor")

    response = client.post(
        "/api/v1/appointments/doctor/availability",
        headers=_headers(doctor_token),
        json={
            "available_date": "2027-01-10",
            "start_time": "09:00",
            "end_time": "10:30",
            "slot_duration_minutes": 30,
        },
    )
    assert response.status_code == 201
    slots = response.json["data"]["slots"]
    assert len(slots) == 3
    assert [slot["slot_start"].split("T")[1] for slot in slots] == [
        "09:00:00",
        "09:30:00",
        "10:00:00",
    ]
    assert all(slot["doctor_id"] == doctor_id for slot in slots)

    listed = client.get(
        "/api/v1/appointments/slots",
        headers=_headers(doctor_token),
        query_string={"doctor_id": doctor_id, "date": "2027-01-10"},
    )
    assert listed.status_code == 200
    assert len(listed.json["data"]["slots"]) == 3


def test_competing_bookings_only_allow_one_success(
    app: Flask,
    client: FlaskClient,
) -> None:
    _, doctor_token = _create_user(app, "doctor-conflict@example.com", "doctor")
    _, patient_one_token = _create_user(app, "patient-one@example.com", "patient")
    _, patient_two_token = _create_user(app, "patient-two@example.com", "patient")

    availability = client.post(
        "/api/v1/appointments/doctor/availability",
        headers=_headers(doctor_token),
        json={
            "available_date": "2027-01-11",
            "start_time": "11:00",
            "end_time": "12:00",
            "slot_duration_minutes": 30,
        },
    )
    slot_id = availability.json["data"]["slots"][0]["id"]

    first = client.post(
        "/api/v1/appointments",
        headers=_headers(patient_one_token),
        json={"slot_id": slot_id},
    )
    second = client.post(
        "/api/v1/appointments",
        headers=_headers(patient_two_token),
        json={"slot_id": slot_id},
    )

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json["error"]["code"] == "slot_conflict"


def test_patient_overlap_cancel_and_reschedule(
    app: Flask,
    client: FlaskClient,
) -> None:
    _, doctor_token = _create_user(app, "doctor-reschedule@example.com", "doctor")
    _, patient_token = _create_user(app, "patient-reschedule@example.com", "patient")

    availability = client.post(
        "/api/v1/appointments/doctor/availability",
        headers=_headers(doctor_token),
        json={
            "available_date": "2027-01-12",
            "start_time": "14:00",
            "end_time": "15:30",
            "slot_duration_minutes": 30,
        },
    )
    slots = availability.json["data"]["slots"]
    first_slot_id = slots[0]["id"]
    second_slot_id = slots[1]["id"]

    booked = client.post(
        "/api/v1/appointments",
        headers=_headers(patient_token),
        json={"slot_id": first_slot_id},
    )
    appointment_id = booked.json["data"]["appointment"]["id"]
    assert booked.status_code == 201

    overlap = client.post(
        "/api/v1/appointments",
        headers=_headers(patient_token),
        json={"slot_id": second_slot_id},
    )
    assert overlap.status_code == 201
    second_appointment_id = overlap.json["data"]["appointment"]["id"]

    cancelled = client.post(
        f"/api/v1/appointments/{appointment_id}/cancel",
        headers=_headers(patient_token),
    )
    assert cancelled.status_code == 200
    assert cancelled.json["data"]["appointment"]["status"] == "cancelled"

    rescheduled = client.post(
        f"/api/v1/appointments/{second_appointment_id}/reschedule",
        headers=_headers(patient_token),
        json={"slot_id": first_slot_id},
    )
    assert rescheduled.status_code == 200
    assert rescheduled.json["data"]["appointment"]["slot"]["id"] == first_slot_id


def test_overlap_and_role_restrictions(
    app: Flask,
    client: FlaskClient,
) -> None:
    _, doctor_token = _create_user(app, "doctor-overlap@example.com", "doctor")
    _, patient_token = _create_user(app, "patient-overlap@example.com", "patient")

    availability = client.post(
        "/api/v1/appointments/doctor/availability",
        headers=_headers(doctor_token),
        json={
            "available_date": "2027-01-13",
            "start_time": "16:00",
            "end_time": "17:00",
            "slot_duration_minutes": 30,
        },
    )
    slots = availability.json["data"]["slots"]

    patient_forbidden = client.post(
        "/api/v1/appointments/doctor/availability",
        headers=_headers(patient_token),
        json={
            "available_date": "2027-01-14",
            "start_time": "09:00",
            "end_time": "10:00",
            "slot_duration_minutes": 30,
        },
    )
    assert patient_forbidden.status_code == 403

    first = client.post(
        "/api/v1/appointments",
        headers=_headers(patient_token),
        json={"slot_id": slots[0]["id"]},
    )
    assert first.status_code == 201

    duplicate = client.post(
        "/api/v1/appointments",
        headers=_headers(patient_token),
        json={"slot_id": slots[0]["id"]},
    )
    assert duplicate.status_code == 409
    assert duplicate.json["error"]["code"] == "slot_conflict"
