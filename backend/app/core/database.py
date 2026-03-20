from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.config import settings

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_schema_compatibility(engine: Engine) -> None:
    inspector = inspect(engine)
    if "workout_sessions" not in inspector.get_table_names():
        return

    existing_columns = {
        column["name"] for column in inspector.get_columns("workout_sessions")
    }
    if "user_timezone" in existing_columns:
        return

    default_timezone = "America/Los_Angeles"
    with engine.begin() as connection:
        connection.execute(
            text(
                "ALTER TABLE workout_sessions "
                "ADD COLUMN user_timezone VARCHAR(120) "
                f"NOT NULL DEFAULT '{default_timezone}'"
            )
        )
        connection.execute(
            text(
                "UPDATE workout_sessions "
                "SET user_timezone = :default_timezone "
                "WHERE user_timezone IS NULL OR user_timezone = ''"
            ),
            {"default_timezone": default_timezone},
        )
