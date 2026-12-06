from pathlib import Path
import sqlite3


# Database location
BASE_DIR = Path(__file__).resolve().parents[2]

DATABASE_DIR = BASE_DIR / "data" / "processed" / "field_verification"
DATABASE_FILE = DATABASE_DIR / "mosquitowatch.db"


# Allowed field verification values
VERIFICATION_STATUSES = [
    "Pending",
    "Visited",
    "Requires follow-up",
]

WATER_PRESENCE_OPTIONS = [
    "Observed",
    "Not observed",
    "Not recorded",
]


def get_connection():
    """Create a database connection."""
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_FILE)
    connection.row_factory = sqlite3.Row

    return connection


def init_db():
    """Create the field verification table if it does not exist."""
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS field_verification (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id TEXT NOT NULL,
                district_name TEXT NOT NULL,
                verification_status TEXT NOT NULL
                    CHECK (
                        verification_status IN (
                            'Pending',
                            'Visited',
                            'Requires follow-up'
                        )
                    ),
                visit_date TEXT,
                water_presence TEXT NOT NULL
                    CHECK (
                        water_presence IN (
                            'Observed',
                            'Not observed',
                            'Not recorded'
                        )
                    ),
                observations TEXT,
                follow_up_notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def add_record(
    candidate_id,
    district_name,
    verification_status,
    visit_date,
    water_presence,
    observations="",
    follow_up_notes="",
):
    """Save a new field verification record."""

    if verification_status not in VERIFICATION_STATUSES:
        raise ValueError("Invalid verification status.")

    if water_presence not in WATER_PRESENCE_OPTIONS:
        raise ValueError("Invalid water presence value.")

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO field_verification (
                candidate_id,
                district_name,
                verification_status,
                visit_date,
                water_presence,
                observations,
                follow_up_notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                candidate_id,
                district_name,
                verification_status,
                visit_date,
                water_presence,
                observations,
                follow_up_notes,
            ),
        )

        return cursor.lastrowid


def get_records(candidate_id=None):
    """Retrieve all records or records for one candidate."""

    with get_connection() as connection:

        if candidate_id:
            rows = connection.execute(
                """
                SELECT *
                FROM field_verification
                WHERE candidate_id = ?
                ORDER BY updated_at DESC, id DESC
                """,
                (candidate_id,),
            ).fetchall()

        else:
            rows = connection.execute(
                """
                SELECT *
                FROM field_verification
                ORDER BY updated_at DESC, id DESC
                """
            ).fetchall()

    return [dict(row) for row in rows]


def update_record(
    record_id,
    verification_status,
    visit_date,
    water_presence,
    observations="",
    follow_up_notes="",
):
    """Update an existing field verification record."""

    if verification_status not in VERIFICATION_STATUSES:
        raise ValueError("Invalid verification status.")

    if water_presence not in WATER_PRESENCE_OPTIONS:
        raise ValueError("Invalid water presence value.")

    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE field_verification
            SET
                verification_status = ?,
                visit_date = ?,
                water_presence = ?,
                observations = ?,
                follow_up_notes = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                verification_status,
                visit_date,
                water_presence,
                observations,
                follow_up_notes,
                record_id,
            ),
        )

        return cursor.rowcount


def delete_record(record_id):
    """Delete a field verification record."""

    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM field_verification
            WHERE id = ?
            """,
            (record_id,),
        )

        return cursor.rowcount