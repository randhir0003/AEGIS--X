
import sqlite3
from pathlib import Path

# Database file location
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "aegis.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


def initialize_database():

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

    conn.commit()
    conn.close()


def add_report(
    reporter_name,
    hazard_type,
    location,
    latitude,
    longitude,
    severity,
    description
):

    conn = get_connection()

    conn.execute("""
        INSERT INTO reports (
            reporter_name,
            hazard_type,
            location,
            latitude,
            longitude,
            severity,
            description
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        reporter_name,
        hazard_type,
        location,
        latitude,
        longitude,
        severity,
        description
    ))

    conn.commit()
    conn.close()


def fetch_reports():

    conn = get_connection()

    cursor = conn.execute("""
        SELECT * FROM reports
        ORDER BY created_at DESC
    """)

    reports = cursor.fetchall()

    conn.close()

    return reports
