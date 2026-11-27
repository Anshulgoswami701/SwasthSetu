import pytest
from flask import Flask
from flask.testing import FlaskClient

from app import create_app
from app.extensions import db


@pytest.fixture
def app(monkeypatch: pytest.MonkeyPatch, tmp_path) -> Flask:
    monkeypatch.setenv("SECRET_KEY", "test-secret-for-swasthsetu-tests-only")
    monkeypatch.setenv(
        "DATABASE_URL",
        "mysql+pymysql://app:pass@localhost/swasthsetu",
    )
    monkeypatch.setenv("TEST_DATABASE_URL", "sqlite://")
    test_app = create_app(testing=True)
    test_app.config["UPLOAD_FOLDER"] = str(tmp_path / "uploads")

    from app.utils.auth import role_required
    from app.utils.responses import success_response
    from app.utils.validation import parse_json_object

    @test_app.post("/_test/validated")
    def validated_test_endpoint():
        payload = parse_json_object(required_fields=("name",))
        return success_response({"name": payload["name"]})

    @test_app.get("/_test/admin-only")
    @role_required("admin")
    def admin_only_test_endpoint():
        return success_response({"authorized": True})

    return test_app


@pytest.fixture(autouse=True)
def database(app: Flask):
    with app.app_context():
        db.create_all()
        yield
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()
