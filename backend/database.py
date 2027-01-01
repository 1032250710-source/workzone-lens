
import os
import sqlite3
from pathlib import Path

DATABASE_NAME = os.getenv(
    "WORKZONE_DB_PATH",
    str(Path(__file__).resolve().parent.parent / "workzone.db")
)

def get_connection():
    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    return connection

def create_tables():
    connection = get_connection()
    cursor = connection.cursor()

    # Existing construction zones table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS construction_zones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            zone_name TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            status TEXT DEFAULT 'Planned',
            construction_type TEXT DEFAULT 'Road Work',
            start_date TEXT,
            expected_completion_date TEXT,
            impact_radius_km REAL DEFAULT 0.5
        )
    """)

    # New citizen reports table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS citizen_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            zone_id INTEGER NOT NULL,
            issue_type TEXT NOT NULL,
            description TEXT,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            photo_filename TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    existing_columns = [
        row["name"]
        for row in cursor.execute(
            "PRAGMA table_info(construction_zones)"
        ).fetchall()
    ]

    new_columns = {
        "construction_type": "TEXT DEFAULT 'Road Work'",
        "start_date": "TEXT",
        "expected_completion_date": "TEXT",
        "impact_radius_km": "REAL DEFAULT 0.5"
    }

    for column, definition in new_columns.items():
        if column not in existing_columns:
            cursor.execute(
                f"ALTER TABLE construction_zones "
                f"ADD COLUMN {column} {definition}"
            )

    connection.commit()
    connection.close()



if __name__ == "__main__":
    create_tables()
    print("Database updated successfully!")

