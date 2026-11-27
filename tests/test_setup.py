import pytest
from flask import Flask
from flask.testing import FlaskClient

from app.config import load_config
from app.extensions import db
from app.models import User


def test_missing_database_configuration_fails_clearly() -> None:
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        load_config(environ={})


def test_testing_configuration_uses_separate_database() -> None:
    config = load_config(
        testing=True,
        environ={
            "SECRET_KEY": "test-secret-for-swasthsetu-tests-only",
            "DATABASE_URL": "mysql+pymysql://app:pass@localhost/swasthsetu",
            "TEST_DATABASE_URL": "mysql+pymysql://test:pass@localhost/swasthsetu_test",
        },
    )

    assert config["SQLALCHEMY_DATABASE_URI"].endswith("/swasthsetu_test")


def test_app_initializes_with_test_configuration(app: Flask) -> None:
    assert app.testing
    assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite://"


def test_root_route_serves_visible_frontend(client: FlaskClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert b"SwasthSetu" in response.data
    assert b"/static/app.js" in response.data


def test_health_endpoint_returns_standard_success_response(client: FlaskClient) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json == {
        "success": True,
        "data": {"status": "ok"},
        "error": None,
    }


def test_unknown_route_returns_standard_not_found_response(client: FlaskClient) -> None:
    response = client.get("/api/v1/not-a-route")

    assert response.status_code == 404
    assert response.json["success"] is False
    assert response.json["data"] is None
    assert response.json["error"]["code"] == "not_found"


def test_missing_required_json_field_returns_standard_validation_error(
    client: FlaskClient,
) -> None:
    response = client.post("/_test/validated", json={})

    assert response.status_code == 400
    assert response.json == {
        "success": False,
        "data": None,
        "error": {
            "code": "missing_required_fields",
            "message": "One or more required fields are missing.",
            "details": {"fields": ["name"]},
        },
    }


def test_non_json_request_returns_standard_unsupported_media_type(
    client: FlaskClient,
) -> None:
    response = client.post("/_test/validated", data="name=patient")

    assert response.status_code == 415
    assert response.json["success"] is False
    assert response.json["error"]["code"] == "invalid_content_type"


def test_malformed_json_returns_standard_bad_request(client: FlaskClient) -> None:
    response = client.post(
        "/_test/validated",
        data='{"name":',
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.json["success"] is False
    assert response.json["error"]["code"] == "bad_request"


def test_patient_registration_hashes_password_and_does_not_accept_role(
    client: FlaskClient,
) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": " Patient@Example.com ", "password": "a-strong-password"},
    )

    assert response.status_code == 201
    user_data = response.json["data"]["user"]
    assert user_data == {
        "id": 1,
        "email": "patient@example.com",
        "role": "patient",
    }
    user = db.session.get(User, user_data["id"])
    assert user is not None
    assert user.password_hash != "a-strong-password"
    assert user.check_password("a-strong-password")


def test_public_registration_rejects_privilege_escalation(client: FlaskClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "admin@example.com",
            "password": "a-strong-password",
            "role": "admin",
        },
    )

    assert response.status_code == 400
    assert response.json["error"]["code"] == "role_not_allowed"
    assert db.session.scalar(db.select(User)) is None


def test_registration_rejects_weak_password(client: FlaskClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "patient@example.com", "password": "short"},
    )

    assert response.status_code == 400
    assert response.json["error"]["code"] == "validation_error"
    assert "password" in response.json["error"]["details"]["fields"]


def test_duplicate_registration_returns_conflict(client: FlaskClient) -> None:
    payload = {"email": "patient@example.com", "password": "a-strong-password"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201

    response = client.post("/api/v1/auth/register", json=payload)

    assert response.status_code == 409
    assert response.json["error"]["code"] == "email_already_registered"


def test_login_returns_bearer_token_and_me_returns_current_user(
    client: FlaskClient,
) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"email": "patient@example.com", "password": "a-strong-password"},
    )

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "PATIENT@example.com", "password": "a-strong-password"},
    )
    token = response.json["data"]["access_token"]
    me_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json["data"]["token_type"] == "Bearer"
    assert me_response.status_code == 200
    assert me_response.json["data"]["user"]["email"] == "patient@example.com"


def test_invalid_credentials_do_not_disclose_account_existence(
    client: FlaskClient,
) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "a-strong-password"},
    )

    assert response.status_code == 401
    assert response.json["error"]["code"] == "invalid_credentials"


def test_protected_endpoint_rejects_missing_invalid_and_expired_tokens(
    client: FlaskClient,
) -> None:
    from datetime import timedelta

    from flask_jwt_extended import create_access_token

    missing = client.get("/_test/admin-only")
    invalid = client.get(
        "/_test/admin-only",
        headers={"Authorization": "Bearer not-a-real-token"},
    )
    with client.application.app_context():
        expired_token = create_access_token(
            identity="1",
            expires_delta=timedelta(seconds=-1),
        )
    expired = client.get(
        "/_test/admin-only",
        headers={"Authorization": f"Bearer {expired_token}"},
    )

    assert missing.status_code == 401
    assert missing.json["error"]["code"] == "authentication_required"
    assert invalid.status_code == 401
    assert invalid.json["error"]["code"] == "invalid_token"
    assert expired.status_code == 401
    assert expired.json["error"]["code"] == "token_expired"


def test_role_guard_uses_persisted_role_and_blocks_other_roles(
    app: Flask,
    client: FlaskClient,
) -> None:
    from flask_jwt_extended import create_access_token

    patient = User(email="patient@example.com", role="patient")
    doctor = User(email="doctor@example.com", role="doctor")
    patient.set_password("a-strong-password")
    doctor.set_password("a-strong-password")
    db.session.add_all([patient, doctor])
    db.session.commit()

    with app.app_context():
        patient_token = create_access_token(identity=str(patient.id))
        doctor_token = create_access_token(identity=str(doctor.id))

    for token in (patient_token, doctor_token):
        response = client.get(
            "/_test/admin-only",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403
        assert response.json["error"]["code"] == "forbidden"


def test_trusted_cli_can_provision_an_admin_account(
    app: Flask,
    client: FlaskClient,
) -> None:
    result = app.test_cli_runner().invoke(
        args=[
            "create-user",
            "--email",
            "admin@example.com",
            "--role",
            "admin",
        ],
        input="a-strong-password\na-strong-password\n",
    )

    assert result.exit_code == 0
    assert "Created admin account" in result.output
    admin = db.session.scalar(db.select(User).where(User.email == "admin@example.com"))
    assert admin is not None
    assert admin.password_hash != "a-strong-password"

    from flask_jwt_extended import create_access_token

    with app.app_context():
        token = create_access_token(identity=str(admin.id))
    response = client.get(
        "/_test/admin-only",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json["data"]["authorized"] is True
