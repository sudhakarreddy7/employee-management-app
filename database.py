
import sqlite3
import os

DB_PATH = os.environ.get("DB_PATH", "employees.db")


def get_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def init_db():
    db = get_db()

    # Employee details
    db.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            profile_picture TEXT,
            email TEXT,
            department TEXT
        )
    """)

    # Login accounts
    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL
                CHECK(role IN ('admin', 'employee')),
            employee_id INTEGER UNIQUE,
            FOREIGN KEY (employee_id)
                REFERENCES employees(id)
        )
    """)

    # Employee attendance
    db.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            check_in TEXT,
            check_out TEXT,
            status TEXT NOT NULL DEFAULT 'Present'
                CHECK(status IN ('Present', 'Absent', 'Leave')),
            marked_by INTEGER,
            FOREIGN KEY (employee_id)
                REFERENCES employees(id),
            FOREIGN KEY (marked_by)
                REFERENCES users(id),
            UNIQUE(employee_id, attendance_date)
        )
    """)

    # Employee tasks
    db.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT NOT NULL DEFAULT 'Pending'
                CHECK(status IN ('Pending', 'In Progress', 'Completed')),
            assigned_at TEXT NOT NULL,
            due_date TEXT,
            FOREIGN KEY (employee_id)
                REFERENCES employees(id)
        )
    """)

    db.commit()
    db.close()
