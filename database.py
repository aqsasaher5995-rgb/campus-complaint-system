import sqlite3
import os
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "complaints.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")


def get_db():
    """Return a new database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # allows access to columns by name
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create tables from schema.sql and seed the default admin account."""
    conn = get_db()
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())

    # Seed the default admin only if one does not already exist
    admin = conn.execute(
        "SELECT user_id FROM users WHERE role = 'admin'"
    ).fetchone()
    if admin is None:
        conn.execute(
            "INSERT INTO users (full_name, reg_no, email, password, role) "
            "VALUES (?, ?, ?, ?, ?)",
            ("System Admin", None, "admin@cuisahiwal.edu.pk",
             generate_password_hash("admin123"), "admin"),
        )
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database created at:", DB_PATH)