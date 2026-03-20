from pathlib import Path
import sys

from sqlalchemy import create_engine, inspect, text

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from backend.app.core.database import ensure_schema_compatibility


def test_ensure_schema_compatibility_adds_user_timezone_to_existing_workout_sessions(
    tmp_path,
) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE workout_sessions (
                    id INTEGER PRIMARY KEY,
                    title VARCHAR(120) NOT NULL,
                    notes TEXT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL
                )
                """
            )
        )
        connection.execute(
            text(
                """
                INSERT INTO workout_sessions (title, notes)
                VALUES ('Legacy Session', 'Created before timezone support')
                """
            )
        )

    ensure_schema_compatibility(engine)

    inspector = inspect(engine)
    column_names = {
        column["name"] for column in inspector.get_columns("workout_sessions")
    }

    assert "user_timezone" in column_names

    with engine.connect() as connection:
        stored_timezone = connection.execute(
            text("SELECT user_timezone FROM workout_sessions WHERE id = 1")
        ).scalar_one()

    assert stored_timezone == "America/Los_Angeles"
