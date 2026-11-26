import pytest
from flask import Flask
from flask.testing import FlaskClient

from app import create_app
from app.config import load_config


@pytest.fixture
def app(monkeypatch: pytest.MonkeyPatch) -> Flask:
    monkeypatch.setenv("SECRET_KEY", "test-secret")
    monkeypatch.setenv(
        "DATABASE_URL",
        "mysql+pymysql://app:pass@localhost/swasthsetu",
    )
    monkeypatch.setenv(
        "TEST_DATABASE_URL",
        "mysql+pymysql://test:pass@localhost/swasthsetu_test",
    )
    test_app = create_app(testing=True)

    from app.utils.validation import parse_json_object
    from app.utils.responses import success_response

    @test_app.post("/_test/validated")
    def validated_test_endpoint():
        payload = parse_json_object(required_fields=("name",))
        return success_response({"name": payload["name"]})

    return test_app


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()


def test_missing_database_configuration_fails_clearly() -> None:
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        load_config(environ={})


def test_testing_configuration_uses_separate_database() -> None:
    config = load_config(
        testing=True,
        environ={
            "SECRET_KEY": "test-secret",
            "DATABASE_URL": "mysql+pymysql://app:pass@localhost/swasthsetu",
            "TEST_DATABASE_URL": "mysql+pymysql://test:pass@localhost/swasthsetu_test",
        },
    )

    assert config["SQLALCHEMY_DATABASE_URI"].endswith("/swasthsetu_test")


def test_app_initializes_with_test_configuration(app: Flask) -> None:
    assert app.testing
    assert app.config["SQLALCHEMY_DATABASE_URI"].endswith("/swasthsetu_test")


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
