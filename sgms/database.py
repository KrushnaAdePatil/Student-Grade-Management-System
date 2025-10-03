"""SQLite database schema, connection management, CRUD helpers, and seed data."""

from __future__ import annotations

import sqlite3
from typing import Any

from flask import current_app, g
from werkzeug.security import generate_password_hash

from sgms.grading import assign_ranks, evaluate_student_profile


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS admins (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'Administrator',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    roll_number TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT '',
    gender TEXT NOT NULL DEFAULT 'Not Specified',
    date_of_birth TEXT NOT NULL DEFAULT '',
    class_name TEXT NOT NULL,
    department TEXT NOT NULL DEFAULT 'Computer Science',
    academic_year TEXT NOT NULL DEFAULT '2026-2027',
    guardian_name TEXT NOT NULL DEFAULT '',
    address TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Active',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_code TEXT NOT NULL UNIQUE,
    subject_name TEXT NOT NULL,
    max_marks REAL NOT NULL DEFAULT 100.0,
    passing_marks REAL NOT NULL DEFAULT 40.0,
    credits REAL NOT NULL DEFAULT 3.0,
    department TEXT NOT NULL DEFAULT 'General',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    subject_id INTEGER NOT NULL,
    marks_obtained REAL NOT NULL,
    remarks TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE,
    UNIQUE (student_id, subject_id)
);
"""


def _configure_connection(conn: sqlite3.Connection) -> sqlite3.Connection:
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def get_db() -> sqlite3.Connection:
    """Return the active SQLite connection for the current request/app context."""
    db_path = current_app.config["DATABASE_PATH"]
    if db_path == ":memory:":
        conn = current_app.extensions.get("memory_db")
        if conn is None:
            conn = _configure_connection(sqlite3.connect(":memory:", check_same_thread=False))
            current_app.extensions["memory_db"] = conn
        return conn

    if "db" not in g:
        g.db = _configure_connection(sqlite3.connect(db_path))
    return g.db


def close_db(exception: Any = None) -> None:
    """Close per-request database connection on teardown."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(seed: bool = True) -> None:
    """Create tables if needed and optionally seed default admin and demo records."""
    db = get_db()
    db.executescript(SCHEMA_SQL)
    db.commit()

    if seed:
        ensure_default_admin(db)
        seed_demo_data_if_empty(db)


def ensure_default_admin(db: sqlite3.Connection) -> None:
    """Ensure the configured default administrator account exists."""
    username = current_app.config["DEFAULT_ADMIN_USERNAME"]
    existing = db.execute("SELECT id FROM admins WHERE username = ?", (username,)).fetchone()
    if existing is None:
        password_hash = generate_password_hash(current_app.config["DEFAULT_ADMIN_PASSWORD"])
        db.execute(
            "INSERT INTO admins (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
            (username, password_hash, current_app.config["DEFAULT_ADMIN_NAME"], "Administrator"),
        )
        db.commit()


def seed_demo_data_if_empty(db: sqlite3.Connection, force: bool = False) -> bool:
    """Populate realistic academic data when the database has no students (or force=True)."""
    if not force:
        count = db.execute("SELECT COUNT(*) AS cnt FROM students").fetchone()["cnt"]
        if count > 0:
            return False

    if force:
        db.execute("DELETE FROM scores")
        db.execute("DELETE FROM students")
        db.execute("DELETE FROM subjects")
        db.commit()

    subjects = [
        ("CS301", "Data Structures & Algorithms", 100.0, 40.0, 4.0, "Computer Science"),
        ("CS302", "Database Management Systems", 100.0, 40.0, 4.0, "Computer Science"),
        ("CS303", "Operating Systems", 100.0, 40.0, 3.0, "Computer Science"),
        ("MA301", "Discrete Mathematics", 100.0, 40.0, 3.0, "Mathematics"),
        ("CS304", "Software Engineering", 100.0, 40.0, 3.0, "Computer Science"),
        ("HS301", "Technical Communication", 100.0, 40.0, 2.0, "Humanities"),
    ]
    db.executemany(
        """
        INSERT INTO subjects (subject_code, subject_name, max_marks, passing_marks, credits, department)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        subjects,
    )

    students = [
        ("CS26-001", "Aarav Sharma", "aarav.sharma@horizon.edu", "+1-555-0101", "Male", "2005-03-14", "CS-III-A", "Computer Science", "2026-2027", "Rajesh Sharma", "142 Oakridge Ave", "Active", "Dean's Merit List nominee"),
        ("CS26-002", "Emily Chen", "emily.chen@horizon.edu", "+1-555-0102", "Female", "2005-07-22", "CS-III-A", "Computer Science", "2026-2027", "David Chen", "88 Pinecrest Blvd", "Active", "Top algorithm lab scorer"),
        ("CS26-003", "Liam O'Connor", "liam.oconnor@horizon.edu", "+1-555-0103", "Male", "2005-01-09", "CS-III-A", "Computer Science", "2026-2027", "Claire O'Connor", "310 Maple St", "Active", "Strong practical project work"),
        ("CS26-004", "Priya Nair", "priya.nair@horizon.edu", "+1-555-0104", "Female", "2005-11-03", "CS-III-A", "Computer Science", "2026-2027", "Suresh Nair", "27 Cedar Ln", "Active", "Consistent performance"),
        ("CS26-005", "Marcus Johnson", "marcus.j@horizon.edu", "+1-555-0105", "Male", "2004-09-18", "CS-III-A", "Computer Science", "2026-2027", "Denise Johnson", "405 Elm Court", "Active", "Needs math tutoring support"),
        ("CS26-006", "Sofia Martinez", "sofia.m@horizon.edu", "+1-555-0106", "Female", "2005-05-27", "CS-III-A", "Computer Science", "2026-2027", "Carlos Martinez", "19 Birchwood Dr", "Active", "Excellent technical writing"),
        ("CS26-007", "Noah Patel", "noah.patel@horizon.edu", "+1-555-0107", "Male", "2005-08-11", "CS-III-B", "Computer Science", "2026-2027", "Vikram Patel", "602 Willow Way", "Active", "Hackathon finalist"),
        ("CS26-008", "Hannah Kim", "hannah.kim@horizon.edu", "+1-555-0108", "Female", "2005-02-19", "CS-III-B", "Computer Science", "2026-2027", "Min-Jae Kim", "74 Aspen Rd", "Active", "Academic Excellence Scholar"),
        ("CS26-009", "Daniel Brooks", "daniel.b@horizon.edu", "+1-555-0109", "Male", "2004-12-06", "CS-III-B", "Computer Science", "2026-2027", "Robert Brooks", "218 Spruce Ave", "Active", "Improving mid-term trend"),
        ("CS26-010", "Ananya Verma", "ananya.v@horizon.edu", "+1-555-0110", "Female", "2005-06-30", "CS-III-B", "Computer Science", "2026-2027", "Meera Verma", "93 Highland Ter", "Active", "Database lab coordinator"),
        ("CS26-011", "Ethan Wright", "ethan.w@horizon.edu", "+1-555-0111", "Male", "2004-10-25", "CS-III-B", "Computer Science", "2026-2027", "Laura Wright", "511 Riverdale Rd", "Active", "Advised extra lab hours"),
        ("CS26-012", "Zara Al-Mansoor", "zara.m@horizon.edu", "+1-555-0112", "Female", "2005-04-15", "CS-III-B", "Computer Science", "2026-2027", "Tariq Al-Mansoor", "129 Summit Pl", "Active", "Well-rounded academic profile"),
    ]
    db.executemany(
        """
        INSERT INTO students (
            roll_number, full_name, email, phone, gender, date_of_birth,
            class_name, department, academic_year, guardian_name, address, status, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        students,
    )
    db.commit()

    student_map = {
        r["roll_number"]: r["id"]
        for r in db.execute("SELECT id, roll_number FROM students").fetchall()
    }
    subject_map = {
        r["subject_code"]: r["id"]
        for r in db.execute("SELECT id, subject_code FROM subjects").fetchall()
    }

    # Realistic score matrix across all 12 students and 6 subjects
    score_matrix = {
        "CS26-001": {"CS301": 94, "CS302": 91, "CS303": 88, "MA301": 92, "CS304": 89, "HS301": 87},
        "CS26-002": {"CS301": 97, "CS302": 95, "CS303": 92, "MA301": 96, "CS304": 93, "HS301": 91},
        "CS26-003": {"CS301": 78, "CS302": 74, "CS303": 71, "MA301": 68, "CS304": 82, "HS301": 76},
        "CS26-004": {"CS301": 85, "CS302": 88, "CS303": 81, "MA301": 79, "CS304": 84, "HS301": 86},
        "CS26-005": {"CS301": 52, "CS302": 48, "CS303": 45, "MA301": 34, "CS304": 58, "HS301": 61},
        "CS26-006": {"CS301": 81, "CS302": 79, "CS303": 76, "MA301": 73, "CS304": 88, "HS301": 94},
        "CS26-007": {"CS301": 89, "CS302": 84, "CS303": 82, "MA301": 77, "CS304": 91, "HS301": 80},
        "CS26-008": {"CS301": 93, "CS302": 94, "CS303": 90, "MA301": 91, "CS304": 95, "HS301": 92},
        "CS26-009": {"CS301": 63, "CS302": 66, "CS303": 59, "MA301": 55, "CS304": 68, "HS301": 72},
        "CS26-010": {"CS301": 84, "CS302": 92, "CS303": 80, "MA301": 78, "CS304": 86, "HS301": 83},
        "CS26-011": {"CS301": 43, "CS302": 41, "CS303": 36, "MA301": 38, "CS304": 49, "HS301": 54},
        "CS26-012": {"CS301": 76, "CS302": 80, "CS303": 74, "MA301": 72, "CS304": 79, "HS301": 85},
    }

    score_rows = []
    for roll, subj_scores in score_matrix.items():
        sid = student_map[roll]
        for code, marks in subj_scores.items():
            sub_id = subject_map[code]
            remark = "Exemplary" if marks >= 90 else ("Needs Re-exam" if marks < 40 else "Satisfactory")
            score_rows.append((sid, sub_id, float(marks), remark))

    db.executemany(
        "INSERT INTO scores (student_id, subject_id, marks_obtained, remarks) VALUES (?, ?, ?, ?)",
        score_rows,
    )
    db.commit()
    return True


def fetch_evaluated_students(
    class_filter: str | None = None,
    search: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch students with their evaluated subject scores and computed class ranks."""
    db = get_db()

    # Fetch all students first so ranks are accurate within cohort or overall
    query = "SELECT * FROM students WHERE 1=1"
    params: list[Any] = []
    if class_filter and class_filter.lower() != "all":
        query += " AND class_name = ?"
        params.append(class_filter)
    query += " ORDER BY roll_number ASC"

    student_rows = [dict(r) for r in db.execute(query, params).fetchall()]
    if not student_rows:
        return []

    student_ids = [s["id"] for s in student_rows]
    placeholders = ",".join("?" for _ in student_ids)
    score_rows = db.execute(
        f"""
        SELECT
            sc.id,
            sc.student_id,
            sc.subject_id,
            sc.marks_obtained,
            sc.remarks,
            sc.updated_at,
            sub.subject_code,
            sub.subject_name,
            sub.max_marks,
            sub.passing_marks,
            sub.credits,
            sub.department AS subject_department
        FROM scores sc
        JOIN subjects sub ON sc.subject_id = sub.id
        WHERE sc.student_id IN ({placeholders})
        ORDER BY sub.subject_code ASC
        """,
        student_ids,
    ).fetchall()

    scores_by_student: dict[int, list[dict[str, Any]]] = {sid: [] for sid in student_ids}
    for row in score_rows:
        scores_by_student[row["student_id"]].append(dict(row))

    evaluated = [
        evaluate_student_profile(student, scores_by_student[student["id"]])
        for student in student_rows
    ]
    assign_ranks(evaluated)

    if search:
        term = search.strip().lower()
        evaluated = [
            s for s in evaluated
            if term in s["roll_number"].lower()
            or term in s["full_name"].lower()
            or term in s["email"].lower()
            or term in s["class_name"].lower()
        ]

    return evaluated


def fetch_student_by_id(student_id: int) -> dict[str, Any] | None:
    """Fetch a single evaluated student profile including rank among peers."""
    db = get_db()
    row = db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    if row is None:
        return None
    all_in_class = fetch_evaluated_students(class_filter=row["class_name"])
    for student in all_in_class:
        if student["id"] == student_id:
            return student
    return None


def fetch_distinct_classes() -> list[str]:
    """Return sorted distinct class names."""
    db = get_db()
    rows = db.execute("SELECT DISTINCT class_name FROM students ORDER BY class_name ASC").fetchall()
    return [r["class_name"] for r in rows]


def fetch_all_subjects() -> list[dict[str, Any]]:
    """Return all subjects ordered by subject code."""
    db = get_db()
    rows = db.execute("SELECT * FROM subjects ORDER BY subject_code ASC").fetchall()
    return [dict(r) for r in rows]
