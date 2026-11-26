import argparse

from sqlalchemy import create_engine, text

from app.config import load_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Check the configured MySQL connection.")
    parser.add_argument(
        "--test",
        action="store_true",
        help="Connect to TEST_DATABASE_URL instead of DATABASE_URL.",
    )
    args = parser.parse_args()

    config = load_config(testing=args.test)
    engine = create_engine(
        str(config["SQLALCHEMY_DATABASE_URI"]),
        pool_pre_ping=True,
    )
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    engine.dispose()
    print("Database connection successful.")


if __name__ == "__main__":
    main()
