import os
from collections.abc import Mapping
from datetime import timedelta

from dotenv import load_dotenv


def load_config(
    *,
    testing: bool = False,
    environ: Mapping[str, str] | None = None,
) -> dict[str, object]:
    load_dotenv()
    values = os.environ if environ is None else environ
    database_key = "TEST_DATABASE_URL" if testing else "DATABASE_URL"
    required_keys = ("SECRET_KEY", database_key)
    missing_keys = [key for key in required_keys if not values.get(key)]
    if missing_keys:
        missing = ", ".join(missing_keys)
        raise RuntimeError(
            f"Missing required configuration: {missing}. "
            "Copy .env.example to .env and set the values."
        )
    if len(values["SECRET_KEY"]) < 32:
        raise RuntimeError("SECRET_KEY must be at least 32 characters long.")

    return {
        "SECRET_KEY": values["SECRET_KEY"],
        "SQLALCHEMY_DATABASE_URI": values[database_key],
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "SQLALCHEMY_ENGINE_OPTIONS": {"pool_pre_ping": True},
        "JWT_ACCESS_TOKEN_EXPIRES": timedelta(minutes=15),
        "UPLOAD_FOLDER": os.environ.get(
            "UPLOAD_FOLDER",
            os.path.join(os.getcwd(), "instance", "uploads"),
        ),
        "MAX_CONTENT_LENGTH": 10 * 1024 * 1024 + 64 * 1024,
        "GEMINI_API_KEY": os.environ.get("GEMINI_API_KEY", ""),
        "GEMINI_MODEL": os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),
        "DIABETES_RISK_MODEL_PATH": os.environ.get(
            "DIABETES_RISK_MODEL_PATH",
            os.path.join(
                os.path.dirname(__file__),
                "ml",
                "artifacts",
                "diabetes_risk.joblib",
            ),
        ),
    }
