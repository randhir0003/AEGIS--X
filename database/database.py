"""SQLite persistence layer for AEGIS-X."""
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "aegis.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database():
    """Create the reports table and safely add verification metadata columns."""
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reporter_name TEXT,
            hazard_type TEXT NOT NULL,
            location TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            severity TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    existing_columns = {
        row[1] for row in conn.execute("PRAGMA table_info(reports)").fetchall()
    }
    migrations = {
        "verification_notes": "TEXT",
        "verified_by": "TEXT",
        "verified_at": "DATETIME",
    }
    for column, sql_type in migrations.items():
        if column not in existing_columns:
            conn.execute(
                f"ALTER TABLE reports ADD COLUMN {column} {sql_type}"
            )

    conn.commit()
    conn.close()


def add_report(
    reporter_name,
    hazard_type,
    location,
    latitude,
    longitude,
    severity,
    description,
):
    conn = get_connection()
    conn.execute("""
        INSERT INTO reports (
            reporter_name, hazard_type, location,
            latitude, longitude, severity, description
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        reporter_name,
        hazard_type,
        location,
        latitude,
        longitude,
        severity,
        description,
    ))
    conn.commit()
    conn.close()


def fetch_reports():
    """Return the original 10-field tuple to preserve existing app compatibility."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT
            id, reporter_name, hazard_type, location,
            latitude, longitude, severity, description,
            status, created_at
        FROM reports
        ORDER BY id DESC
    """).fetchall()
    conn.close()
    return rows


def update_report_verification(
    report_id,
    status,
    verification_notes="",
    verified_by="Admin",
):
    """Update a report's human-review status and audit metadata."""
    allowed_statuses = {"Pending", "Verified", "Rejected"}
    if status not in allowed_statuses:
        raise ValueError(
            f"Invalid status. Allowed values: {', '.join(sorted(allowed_statuses))}"
        )

    conn = get_connection()
    cursor = conn.execute("""
        UPDATE reports
        SET
            status = ?,
            verification_notes = ?,
            verified_by = ?,
            verified_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (
        status,
        verification_notes.strip(),
        verified_by.strip() or "Admin",
        int(report_id),
    ))
    conn.commit()
    updated = cursor.rowcount
    conn.close()

    if updated == 0:
        raise ValueError(f"Report ID {report_id} was not found.")
    return updated


def fetch_verification_details(report_id):
    """Return stored review metadata for one report."""
    conn = get_connection()
    row = conn.execute("""
        SELECT status, verification_notes, verified_by, verified_at
        FROM reports
        WHERE id = ?
    """, (int(report_id),)).fetchone()
    conn.close()
    return row
