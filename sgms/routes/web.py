"""HTML page routes for the Student Grade Management System web portal."""

from __future__ import annotations

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from sgms.auth import authenticate_admin, current_admin, login_required
from sgms.database import (
    fetch_all_subjects,
    fetch_distinct_classes,
    fetch_evaluated_students,
    fetch_student_by_id,
)
from sgms.grading import GRADE_SCALE, compute_class_statistics

web_bp = Blueprint("web", __name__)


@web_bp.app_context_processor
def inject_globals():
    return {
        "admin": current_admin(),
        "institution_name": current_app.config["INSTITUTION_NAME"],
        "institution_subtitle": current_app.config["INSTITUTION_SUBTITLE"],
        "academic_year": current_app.config["ACADEMIC_YEAR"],
        "grade_scale": GRADE_SCALE,
    }


@web_bp.route("/")
def index():
    if session.get("admin_id"):
        return redirect(url_for("web.dashboard"))
    return redirect(url_for("web.login"))


@web_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("admin_id"):
        return redirect(url_for("web.dashboard"))

    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        admin = authenticate_admin(username, password)
        if admin is None:
            error = "Invalid username or password. Please check the demo credentials below."
        else:
            session["admin_id"] = admin["id"]
            session["admin_username"] = admin["username"]
            session["admin_full_name"] = admin["full_name"]
            session["admin_role"] = admin["role"]
            next_url = request.args.get("next")
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            return redirect(url_for("web.dashboard"))

    return render_template(
        "login.html",
        error=error,
        demo_username=current_app.config["DEFAULT_ADMIN_USERNAME"],
        demo_password=current_app.config["DEFAULT_ADMIN_PASSWORD"],
    )


@web_bp.route("/logout", methods=["POST", "GET"])
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("web.login"))


@web_bp.route("/dashboard")
@login_required
def dashboard():
    class_filter = request.args.get("class_name", "All")
    classes = fetch_distinct_classes()
    students = fetch_evaluated_students(class_filter=class_filter)
    stats = compute_class_statistics(students)
    subjects = fetch_all_subjects()
    return render_template(
        "dashboard.html",
        active_page="dashboard",
        classes=classes,
        selected_class=class_filter,
        students=students,
        stats=stats,
        subjects=subjects,
    )


@web_bp.route("/students")
@login_required
def students_page():
    class_filter = request.args.get("class_name", "All")
    search = request.args.get("search", "").strip()
    classes = fetch_distinct_classes()
    students = fetch_evaluated_students(class_filter=class_filter, search=search)
    subjects = fetch_all_subjects()
    return render_template(
        "students.html",
        active_page="students",
        classes=classes,
        selected_class=class_filter,
        search_query=search,
        students=students,
        subjects=subjects,
    )


@web_bp.route("/students/<int:student_id>")
@login_required
def student_detail(student_id: int):
    student = fetch_student_by_id(student_id)
    if student is None:
        flash("Student profile not found.", "error")
        return redirect(url_for("web.students_page"))

    subjects = fetch_all_subjects()
    cohort = fetch_evaluated_students(class_filter=student["class_name"])
    cohort_stats = compute_class_statistics(cohort)
    return render_template(
        "student_detail.html",
        active_page="students",
        student=student,
        subjects=subjects,
        cohort_stats=cohort_stats,
    )


@web_bp.route("/scores")
@login_required
def scores_page():
    class_filter = request.args.get("class_name", "All")
    selected_student_id = request.args.get("student_id", type=int)
    classes = fetch_distinct_classes()
    students = fetch_evaluated_students(class_filter=class_filter)
    subjects = fetch_all_subjects()

    selected_student = None
    if selected_student_id:
        selected_student = fetch_student_by_id(selected_student_id)
    elif students:
        selected_student = students[0]

    return render_template(
        "scores.html",
        active_page="scores",
        classes=classes,
        selected_class=class_filter,
        students=students,
        subjects=subjects,
        selected_student=selected_student,
    )


@web_bp.route("/subjects")
@login_required
def subjects_page():
    subjects = fetch_all_subjects()
    all_students = fetch_evaluated_students()
    stats = compute_class_statistics(all_students)
    stats_by_subject = {s["subject_id"]: s for s in stats["subject_stats"]}
    return render_template(
        "subjects.html",
        active_page="subjects",
        subjects=subjects,
        stats_by_subject=stats_by_subject,
    )


@web_bp.route("/analytics")
@login_required
def analytics_page():
    class_filter = request.args.get("class_name", "All")
    classes = fetch_distinct_classes()
    students = fetch_evaluated_students(class_filter=class_filter)
    stats = compute_class_statistics(students)
    return render_template(
        "analytics.html",
        active_page="analytics",
        classes=classes,
        selected_class=class_filter,
        students=students,
        stats=stats,
    )


@web_bp.route("/students/<int:student_id>/report-card")
@login_required
def report_card(student_id: int):
    student = fetch_student_by_id(student_id)
    if student is None:
        flash("Student not found.", "error")
        return redirect(url_for("web.students_page"))

    cohort = fetch_evaluated_students(class_filter=student["class_name"])
    cohort_stats = compute_class_statistics(cohort)
    return render_template(
        "report_card.html",
        active_page="students",
        student=student,
        cohort_stats=cohort_stats,
    )
