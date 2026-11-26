import os
from collections.abc import Mapping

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

    return {
        "SECRET_KEY": values["SECRET_KEY"],
        "SQLALCHEMY_DATABASE_URI": values[database_key],
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "SQLALCHEMY_ENGINE_OPTIONS": {"pool_pre_ping": True},
    }
