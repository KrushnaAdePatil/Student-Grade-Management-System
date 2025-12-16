"""RESTful JSON API endpoints for students, subjects, scores, analytics, and exports."""

from __future__ import annotations

import sqlite3
from typing import Any

from flask import Blueprint, Response, current_app, jsonify, request

from sgms.auth import api_login_required
from sgms.database import (
    fetch_all_subjects,
    fetch_evaluated_students,
    fetch_student_by_id,
    get_db,
    seed_demo_data_if_empty,
)
from sgms.exports import (
    generate_class_csv,
    generate_class_excel,
    generate_student_report_pdf,
)
from sgms.grading import compute_class_statistics

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _parse_float(value: Any, field_name: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"'{field_name}' must be a valid number.") from exc


def _validate_student_payload(data: dict[str, Any]) -> dict[str, str]:
    roll_number = str(data.get("roll_number", "")).strip()
    full_name = str(data.get("full_name", "")).strip()
    class_name = str(data.get("class_name", "")).strip()

    if not roll_number:
        raise ValueError("Roll Number is required.")
    if not full_name:
        raise ValueError("Full Name is required.")
    if not class_name:
        raise ValueError("Class / Section is required.")

    return {
        "roll_number": roll_number,
        "full_name": full_name,
        "email": str(data.get("email", "")).strip(),
        "phone": str(data.get("phone", "")).strip(),
        "gender": str(data.get("gender", "Not Specified")).strip() or "Not Specified",
        "date_of_birth": str(data.get("date_of_birth", "")).strip(),
        "class_name": class_name,
        "department": str(data.get("department", "Computer Science")).strip() or "Computer Science",
        "academic_year": str(data.get("academic_year", current_app.config["ACADEMIC_YEAR"])).strip(),
        "guardian_name": str(data.get("guardian_name", "")).strip(),
        "address": str(data.get("address", "")).strip(),
        "status": str(data.get("status", "Active")).strip() or "Active",
        "notes": str(data.get("notes", "")).strip(),
    }


def _validate_subject_payload(data: dict[str, Any]) -> dict[str, Any]:
    code = str(data.get("subject_code", "")).strip().upper()
    name = str(data.get("subject_name", "")).strip()
    if not code:
        raise ValueError("Subject Code is required.")
    if not name:
        raise ValueError("Subject Name is required.")

    max_marks = _parse_float(data.get("max_marks", 100), "max_marks")
    passing_marks = _parse_float(data.get("passing_marks", 40), "passing_marks")
    credits = _parse_float(data.get("credits", 3), "credits")

    if max_marks <= 0 or max_marks > 1000:
        raise ValueError("Maximum marks must be between 1 and 1000.")
    if passing_marks < 0 or passing_marks > max_marks:
        raise ValueError("Passing marks must be between 0 and Maximum marks.")
    if credits <= 0 or credits > 20:
        raise ValueError("Credits must be between 0.5 and 20.")

    return {
        "subject_code": code,
        "subject_name": name,
        "max_marks": round(max_marks, 2),
        "passing_marks": round(passing_marks, 2),
        "credits": round(credits, 2),
        "department": str(data.get("department", "General")).strip() or "General",
    }


# ---------------------------------------------------------------------------
# Students API
# ---------------------------------------------------------------------------


@api_bp.route("/students", methods=["GET"])
@api_login_required
def list_students():
    class_name = request.args.get("class_name")
    search = request.args.get("search")
    students = fetch_evaluated_students(class_filter=class_name, search=search)
    return jsonify({"students": students, "count": len(students)})


@api_bp.route("/students/<int:student_id>", methods=["GET"])
@api_login_required
def get_student(student_id: int):
    student = fetch_student_by_id(student_id)
    if student is None:
        return jsonify({"error": "Student not found."}), 404
    return jsonify({"student": student})


@api_bp.route("/students", methods=["POST"])
@api_login_required
def create_student():
    data = request.get_json(silent=True) or {}
    try:
        cleaned = _validate_student_payload(data)
    except ValueError as err:
        return jsonify({"error": str(err)}), 400

    db = get_db()
    try:
        cursor = db.execute(
            """
            INSERT INTO students (
                roll_number, full_name, email, phone, gender, date_of_birth,
                class_name, department, academic_year, guardian_name, address, status, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cleaned["roll_number"],
                cleaned["full_name"],
                cleaned["email"],
                cleaned["phone"],
                cleaned["gender"],
                cleaned["date_of_birth"],
                cleaned["class_name"],
                cleaned["department"],
                cleaned["academic_year"],
                cleaned["guardian_name"],
                cleaned["address"],
                cleaned["status"],
                cleaned["notes"],
            ),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": f"Roll Number '{cleaned['roll_number']}' already exists."}), 409

    student = fetch_student_by_id(cursor.lastrowid)
    return jsonify({"message": "Student profile created successfully.", "student": student}), 201


@api_bp.route("/students/<int:student_id>", methods=["PUT"])
@api_login_required
def update_student(student_id: int):
    db = get_db()
    existing = db.execute("SELECT id FROM students WHERE id = ?", (student_id,)).fetchone()
    if existing is None:
        return jsonify({"error": "Student not found."}), 404

    data = request.get_json(silent=True) or {}
    try:
        cleaned = _validate_student_payload(data)
    except ValueError as err:
        return jsonify({"error": str(err)}), 400

    try:
        db.execute(
            """
            UPDATE students
            SET roll_number = ?, full_name = ?, email = ?, phone = ?, gender = ?,
                date_of_birth = ?, class_name = ?, department = ?, academic_year = ?,
                guardian_name = ?, address = ?, status = ?, notes = ?, updated_at = datetime('now')
            WHERE id = ?
            """,
            (
                cleaned["roll_number"],
                cleaned["full_name"],
                cleaned["email"],
                cleaned["phone"],
                cleaned["gender"],
                cleaned["date_of_birth"],
                cleaned["class_name"],
                cleaned["department"],
                cleaned["academic_year"],
                cleaned["guardian_name"],
                cleaned["address"],
                cleaned["status"],
                cleaned["notes"],
                student_id,
            ),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": f"Roll Number '{cleaned['roll_number']}' is already assigned to another student."}), 409

    student = fetch_student_by_id(student_id)
    return jsonify({"message": "Student profile updated successfully.", "student": student})


@api_bp.route("/students/<int:student_id>", methods=["DELETE"])
@api_login_required
def delete_student(student_id: int):
    db = get_db()
    existing = db.execute("SELECT id, full_name FROM students WHERE id = ?", (student_id,)).fetchone()
    if existing is None:
        return jsonify({"error": "Student not found."}), 404

    db.execute("DELETE FROM students WHERE id = ?", (student_id,))
    db.commit()
    return jsonify({"message": f"Deleted student '{existing['full_name']}' and associated marks."})


# ---------------------------------------------------------------------------
# Subjects API
# ---------------------------------------------------------------------------


@api_bp.route("/subjects", methods=["GET"])
@api_login_required
def list_subjects():
    subjects = fetch_all_subjects()
    return jsonify({"subjects": subjects, "count": len(subjects)})


@api_bp.route("/subjects", methods=["POST"])
@api_login_required
def create_subject():
    data = request.get_json(silent=True) or {}
    try:
        cleaned = _validate_subject_payload(data)
    except ValueError as err:
        return jsonify({"error": str(err)}), 400

    db = get_db()
    try:
        cursor = db.execute(
            """
            INSERT INTO subjects (subject_code, subject_name, max_marks, passing_marks, credits, department)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                cleaned["subject_code"],
                cleaned["subject_name"],
                cleaned["max_marks"],
                cleaned["passing_marks"],
                cleaned["credits"],
                cleaned["department"],
            ),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": f"Subject Code '{cleaned['subject_code']}' already exists."}), 409

    subject = dict(db.execute("SELECT * FROM subjects WHERE id = ?", (cursor.lastrowid,)).fetchone())
    return jsonify({"message": "Subject created successfully.", "subject": subject}), 201


@api_bp.route("/subjects/<int:subject_id>", methods=["PUT"])
@api_login_required
def update_subject(subject_id: int):
    db = get_db()
    existing = db.execute("SELECT id FROM subjects WHERE id = ?", (subject_id,)).fetchone()
    if existing is None:
        return jsonify({"error": "Subject not found."}), 404

    data = request.get_json(silent=True) or {}
    try:
        cleaned = _validate_subject_payload(data)
    except ValueError as err:
        return jsonify({"error": str(err)}), 400

    # Ensure existing scores don't exceed the updated max_marks
    max_existing = db.execute(
        "SELECT MAX(marks_obtained) AS max_sc FROM scores WHERE subject_id = ?",
        (subject_id,),
    ).fetchone()["max_sc"]
    if max_existing is not None and cleaned["max_marks"] < max_existing:
        return jsonify(
            {
                "error": (
                    f"Cannot lower Max Marks to {cleaned['max_marks']} because a recorded "
                    f"student score is {max_existing}."
                )
            }
        ), 400

    try:
        db.execute(
            """
            UPDATE subjects
            SET subject_code = ?, subject_name = ?, max_marks = ?, passing_marks = ?, credits = ?, department = ?
            WHERE id = ?
            """,
            (
                cleaned["subject_code"],
                cleaned["subject_name"],
                cleaned["max_marks"],
                cleaned["passing_marks"],
                cleaned["credits"],
                cleaned["department"],
                subject_id,
            ),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": f"Subject Code '{cleaned['subject_code']}' already exists."}), 409

    subject = dict(db.execute("SELECT * FROM subjects WHERE id = ?", (subject_id,)).fetchone())
    return jsonify({"message": "Subject updated successfully.", "subject": subject})


@api_bp.route("/subjects/<int:subject_id>", methods=["DELETE"])
@api_login_required
def delete_subject(subject_id: int):
    db = get_db()
    existing = db.execute("SELECT id, subject_name FROM subjects WHERE id = ?", (subject_id,)).fetchone()
    if existing is None:
        return jsonify({"error": "Subject not found."}), 404

    db.execute("DELETE FROM subjects WHERE id = ?", (subject_id,))
    db.commit()
    return jsonify({"message": f"Deleted subject '{existing['subject_name']}'."})


# ---------------------------------------------------------------------------
# Scores API (Add / Update / Bulk Save / Delete)
# ---------------------------------------------------------------------------


@api_bp.route("/scores", methods=["POST"])
@api_login_required
def upsert_score():
    """Add or update a single student-subject score entry."""
    data = request.get_json(silent=True) or {}
    try:
        student_id = int(data.get("student_id", 0))
        subject_id = int(data.get("subject_id", 0))
        marks = _parse_float(data.get("marks_obtained"), "marks_obtained")
    except (TypeError, ValueError) as err:
        return jsonify({"error": str(err)}), 400

    remarks = str(data.get("remarks", "")).strip()
    db = get_db()

    student = db.execute("SELECT id FROM students WHERE id = ?", (student_id,)).fetchone()
    if student is None:
        return jsonify({"error": "Selected student does not exist."}), 404

    subject = db.execute("SELECT id, max_marks, subject_name FROM subjects WHERE id = ?", (subject_id,)).fetchone()
    if subject is None:
        return jsonify({"error": "Selected subject does not exist."}), 404

    if marks < 0 or marks > float(subject["max_marks"]):
        return jsonify(
            {"error": f"Marks for {subject['subject_name']} must be between 0 and {subject['max_marks']}."}
        ), 400

    existing = db.execute(
        "SELECT id FROM scores WHERE student_id = ? AND subject_id = ?",
        (student_id, subject_id),
    ).fetchone()

    if existing:
        db.execute(
            "UPDATE scores SET marks_obtained = ?, remarks = ?, updated_at = datetime('now') WHERE id = ?",
            (round(marks, 2), remarks, existing["id"]),
        )
        action = "updated"
    else:
        db.execute(
            "INSERT INTO scores (student_id, subject_id, marks_obtained, remarks) VALUES (?, ?, ?, ?)",
            (student_id, subject_id, round(marks, 2), remarks),
        )
        action = "added"

    db.commit()
    updated_student = fetch_student_by_id(student_id)
    return jsonify({"message": f"Score entry {action} successfully.", "student": updated_student}), (
        201 if action == "added" else 200
    )


@api_bp.route("/scores/<int:score_id>", methods=["PUT"])
@api_login_required
def update_score(score_id: int):
    db = get_db()
    row = db.execute(
        """
        SELECT sc.id, sc.student_id, sub.max_marks, sub.subject_name
        FROM scores sc
        JOIN subjects sub ON sc.subject_id = sub.id
        WHERE sc.id = ?
        """,
        (score_id,),
    ).fetchone()
    if row is None:
        return jsonify({"error": "Score entry not found."}), 404

    data = request.get_json(silent=True) or {}
    try:
        marks = _parse_float(data.get("marks_obtained"), "marks_obtained")
    except ValueError as err:
        return jsonify({"error": str(err)}), 400

    if marks < 0 or marks > float(row["max_marks"]):
        return jsonify(
            {"error": f"Marks for {row['subject_name']} must be between 0 and {row['max_marks']}."}
        ), 400

    remarks = str(data.get("remarks", "")).strip()
    db.execute(
        "UPDATE scores SET marks_obtained = ?, remarks = ?, updated_at = datetime('now') WHERE id = ?",
        (round(marks, 2), remarks, score_id),
    )
    db.commit()
    updated_student = fetch_student_by_id(row["student_id"])
    return jsonify({"message": "Score entry updated successfully.", "student": updated_student})


@api_bp.route("/scores/bulk", methods=["POST"])
@api_login_required
def bulk_save_student_scores():
    """Save or remove multiple subject scores for a single student in one request."""
    data = request.get_json(silent=True) or {}
    try:
        student_id = int(data.get("student_id", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "Valid student_id is required."}), 400

    entries = data.get("entries")
    if not isinstance(entries, list):
        return jsonify({"error": "'entries' must be a list of subject score objects."}), 400

    db = get_db()
    if db.execute("SELECT id FROM students WHERE id = ?", (student_id,)).fetchone() is None:
        return jsonify({"error": "Student not found."}), 404

    subjects_by_id = {r["id"]: dict(r) for r in db.execute("SELECT * FROM subjects").fetchall()}

    validated: list[tuple[int, float | None, str]] = []
    for item in entries:
        try:
            subject_id = int(item.get("subject_id", 0))
        except (TypeError, ValueError):
            return jsonify({"error": "Each entry must have a valid subject_id."}), 400

        subject = subjects_by_id.get(subject_id)
        if subject is None:
            return jsonify({"error": f"Subject ID {subject_id} does not exist."}), 404

        raw_marks = item.get("marks_obtained")
        remarks = str(item.get("remarks", "")).strip()
        if raw_marks is None or str(raw_marks).strip() == "":
            validated.append((subject_id, None, remarks))
            continue

        try:
            marks = _parse_float(raw_marks, subject["subject_name"])
        except ValueError as err:
            return jsonify({"error": str(err)}), 400

        if marks < 0 or marks > float(subject["max_marks"]):
            return jsonify(
                {"error": f"Marks for {subject['subject_name']} must be between 0 and {subject['max_marks']}."}
            ), 400
        validated.append((subject_id, round(marks, 2), remarks))

    for subject_id, marks, remarks in validated:
        if marks is None:
            db.execute(
                "DELETE FROM scores WHERE student_id = ? AND subject_id = ?",
                (student_id, subject_id),
            )
        else:
            existing = db.execute(
                "SELECT id FROM scores WHERE student_id = ? AND subject_id = ?",
                (student_id, subject_id),
            ).fetchone()
            if existing:
                db.execute(
                    "UPDATE scores SET marks_obtained = ?, remarks = ?, updated_at = datetime('now') WHERE id = ?",
                    (marks, remarks, existing["id"]),
                )
            else:
                db.execute(
                    "INSERT INTO scores (student_id, subject_id, marks_obtained, remarks) VALUES (?, ?, ?, ?)",
                    (student_id, subject_id, marks, remarks),
                )

    db.commit()
    updated_student = fetch_student_by_id(student_id)
    return jsonify({"message": "Student marks saved successfully.", "student": updated_student})


@api_bp.route("/scores/<int:score_id>", methods=["DELETE"])
@api_login_required
def delete_score(score_id: int):
    db = get_db()
    existing = db.execute("SELECT id, student_id FROM scores WHERE id = ?", (score_id,)).fetchone()
    if existing is None:
        return jsonify({"error": "Score entry not found."}), 404

    db.execute("DELETE FROM scores WHERE id = ?", (score_id,))
    db.commit()
    updated_student = fetch_student_by_id(existing["student_id"])
    return jsonify({"message": "Score entry deleted successfully.", "student": updated_student})


# ---------------------------------------------------------------------------
# Class Statistics & Exports
# ---------------------------------------------------------------------------


@api_bp.route("/stats", methods=["GET"])
@api_login_required
def class_statistics():
    class_name = request.args.get("class_name")
    students = fetch_evaluated_students(class_filter=class_name)
    stats = compute_class_statistics(students)
    return jsonify({"class_name": class_name or "All", "stats": stats})


@api_bp.route("/students/<int:student_id>/report-card.pdf", methods=["GET"])
@api_login_required
def download_report_card_pdf(student_id: int):
    student = fetch_student_by_id(student_id)
    if student is None:
        return jsonify({"error": "Student not found."}), 404

    cohort = fetch_evaluated_students(class_filter=student["class_name"])
    stats = compute_class_statistics(cohort)
    pdf_bytes = generate_student_report_pdf(
        student=student,
        class_stats=stats,
        institution_name=current_app.config["INSTITUTION_NAME"],
        institution_subtitle=current_app.config["INSTITUTION_SUBTITLE"],
    )
    safe_roll = "".join(c for c in student["roll_number"] if c.isalnum() or c in "-_")
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="Report_Card_{safe_roll}.pdf"'},
    )


@api_bp.route("/export/excel", methods=["GET"])
@api_login_required
def export_excel():
    class_name = request.args.get("class_name")
    students = fetch_evaluated_students(class_filter=class_name)
    subjects = fetch_all_subjects()
    stats = compute_class_statistics(students)
    xlsx_bytes = generate_class_excel(
        students=students,
        subjects=subjects,
        class_stats=stats,
        class_label=class_name or "All Classes",
    )
    suffix = (class_name or "All_Classes").replace(" ", "_")
    return Response(
        xlsx_bytes,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="Gradebook_{suffix}.xlsx"'},
    )


@api_bp.route("/export/csv", methods=["GET"])
@api_login_required
def export_csv():
    class_name = request.args.get("class_name")
    students = fetch_evaluated_students(class_filter=class_name)
    csv_bytes = generate_class_csv(students)
    suffix = (class_name or "All_Classes").replace(" ", "_")
    return Response(
        csv_bytes,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="Student_Grades_{suffix}.csv"'},
    )


@api_bp.route("/demo/reseed", methods=["POST"])
@api_login_required
def reseed_demo_data():
    db = get_db()
    seed_demo_data_if_empty(db, force=True)
    return jsonify({"message": "Sample academic dataset has been restored."})
