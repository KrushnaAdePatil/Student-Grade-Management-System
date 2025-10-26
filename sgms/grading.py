"""Pure academic grading and statistical calculation engine.

Provides transparent, deterministic formulas for:
- Subject-level percentages, letter grades, grade points (4.0 scale), and pass/fail status
- Student-level total marks, overall percentage, credit-weighted GPA, GPA percentage, and rank
- Class-wide statistics (mean, median, standard deviation, pass rate, grade distribution,
  subject analytics, top performers, and students needing academic support)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any


GRADE_SCALE: list[dict[str, Any]] = [
    {"min_pct": 90.0, "grade": "A+", "points": 4.00, "remark": "Outstanding"},
    {"min_pct": 80.0, "grade": "A",  "points": 3.70, "remark": "Excellent"},
    {"min_pct": 75.0, "grade": "B+", "points": 3.30, "remark": "Very Good"},
    {"min_pct": 70.0, "grade": "B",  "points": 3.00, "remark": "Good"},
    {"min_pct": 60.0, "grade": "C+", "points": 2.50, "remark": "Above Average"},
    {"min_pct": 50.0, "grade": "C",  "points": 2.00, "remark": "Average"},
    {"min_pct": 40.0, "grade": "D",  "points": 1.00, "remark": "Pass"},
    {"min_pct": 0.0,  "grade": "F",  "points": 0.00, "remark": "Fail"},
]

GRADE_ORDER = ["A+", "A", "B+", "B", "C+", "C", "D", "F"]


def percentage_to_grade(percentage: float, passed: bool = True) -> tuple[str, float, str]:
    """Convert a numeric percentage (0-100) into (letter_grade, grade_points, remark)."""
    if not passed:
        return "F", 0.00, "Fail"
    clamped = max(0.0, min(100.0, float(percentage)))
    for band in GRADE_SCALE:
        if clamped >= band["min_pct"]:
            return band["grade"], band["points"], band["remark"]
    return "F", 0.00, "Fail"


def evaluate_subject_score(score_row: dict[str, Any]) -> dict[str, Any]:
    """Compute derived metrics for a single student-subject score entry."""
    obtained = float(score_row["marks_obtained"])
    max_marks = float(score_row["max_marks"])
    passing_marks = float(score_row["passing_marks"])
    credits = float(score_row.get("credits", 3.0) or 3.0)

    pct = round((obtained / max_marks) * 100.0, 2) if max_marks > 0 else 0.0
    passed = obtained >= passing_marks
    letter_grade, grade_points, remark = percentage_to_grade(pct, passed=passed)

    return {
        **score_row,
        "marks_obtained": round(obtained, 2),
        "max_marks": round(max_marks, 2),
        "passing_marks": round(passing_marks, 2),
        "credits": credits,
        "percentage": pct,
        "passed": passed,
        "status": "Pass" if passed else "Fail",
        "letter_grade": letter_grade,
        "grade_points": round(grade_points, 2),
        "remark": remark,
    }


def academic_standing(percentage: float, all_passed: bool, subject_count: int) -> str:
    """Return a clear academic standing label for transcripts and report cards."""
    if subject_count == 0:
        return "Not Evaluated"
    if not all_passed:
        return "Needs Improvement (Backlog)"
    if percentage >= 85.0:
        return "First Class with Distinction"
    if percentage >= 70.0:
        return "First Class"
    if percentage >= 55.0:
        return "Second Class"
    return "Pass"


def evaluate_student_profile(
    student: dict[str, Any],
    raw_scores: list[dict[str, Any]],
) -> dict[str, Any]:
    """Aggregate subject scores into a complete academic summary for one student."""
    evaluated_scores = [evaluate_subject_score(row) for row in raw_scores]
    evaluated_scores.sort(key=lambda item: item.get("subject_code", ""))

    subject_count = len(evaluated_scores)
    if subject_count == 0:
        return {
            **student,
            "scores": [],
            "subject_count": 0,
            "total_obtained": 0.0,
            "total_max": 0.0,
            "overall_percentage": 0.0,
            "gpa": 0.0,
            "gpa_percentage": 0.0,
            "overall_grade": "N/A",
            "overall_status": "Pending",
            "academic_standing": "Not Evaluated",
            "passed_subjects": 0,
            "failed_subjects": 0,
            "total_credits": 0.0,
            "rank": None,
        }

    total_obtained = round(sum(s["marks_obtained"] for s in evaluated_scores), 2)
    total_max = round(sum(s["max_marks"] for s in evaluated_scores), 2)
    overall_pct = round((total_obtained / total_max) * 100.0, 2) if total_max > 0 else 0.0

    total_credits = sum(s["credits"] for s in evaluated_scores)
    if total_credits > 0:
        weighted_points = sum(s["grade_points"] * s["credits"] for s in evaluated_scores)
        gpa = round(weighted_points / total_credits, 2)
    else:
        gpa = round(sum(s["grade_points"] for s in evaluated_scores) / subject_count, 2)

    gpa_percentage = round((gpa / 4.0) * 100.0, 2)

    passed_subjects = sum(1 for s in evaluated_scores if s["passed"])
    failed_subjects = subject_count - passed_subjects
    all_passed = failed_subjects == 0

    overall_grade, _, _ = percentage_to_grade(overall_pct, passed=all_passed)
    standing = academic_standing(overall_pct, all_passed, subject_count)

    return {
        **student,
        "scores": evaluated_scores,
        "subject_count": subject_count,
        "total_obtained": total_obtained,
        "total_max": total_max,
        "overall_percentage": overall_pct,
        "gpa": gpa,
        "gpa_percentage": gpa_percentage,
        "overall_grade": overall_grade,
        "overall_status": "Pass" if all_passed else "Fail",
        "academic_standing": standing,
        "passed_subjects": passed_subjects,
        "failed_subjects": failed_subjects,
        "total_credits": round(total_credits, 1),
        "rank": None,
    }


def assign_ranks(evaluated_students: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Assign competition ranks (1, 2, 2, 4...) to evaluated students by percentage & GPA."""
    ranked = [s for s in evaluated_students if s["subject_count"] > 0]
    ranked.sort(
        key=lambda s: (
            s["overall_status"] == "Pass",
            s["overall_percentage"],
            s["gpa"],
            s["total_obtained"],
        ),
        reverse=True,
    )

    prev_key = None
    current_rank = 0
    for idx, student in enumerate(ranked, start=1):
        key = (student["overall_status"] == "Pass", student["overall_percentage"], student["gpa"])
        if key != prev_key:
            current_rank = idx
            prev_key = key
        student["rank"] = current_rank

    return evaluated_students


def _median(values: list[float]) -> float:
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    n = len(sorted_vals)
    mid = n // 2
    if n % 2 == 1:
        return round(sorted_vals[mid], 2)
    return round((sorted_vals[mid - 1] + sorted_vals[mid]) / 2.0, 2)


def _std_dev(values: list[float], mean: float) -> float:
    if len(values) < 2:
        return 0.0
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    return round(math.sqrt(variance), 2)


def compute_class_statistics(
    evaluated_students: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute comprehensive class-wide statistics across evaluated students."""
    total_students = len(evaluated_students)
    evaluated = [s for s in evaluated_students if s["subject_count"] > 0]
    evaluated_count = len(evaluated)

    grade_distribution = {grade: 0 for grade in GRADE_ORDER}
    for s in evaluated:
        grade = s["overall_grade"]
        if grade in grade_distribution:
            grade_distribution[grade] += 1

    if evaluated_count == 0:
        return {
            "total_students": total_students,
            "evaluated_students": 0,
            "pending_students": total_students,
            "passed_students": 0,
            "failed_students": 0,
            "pass_rate": 0.0,
            "average_percentage": 0.0,
            "median_percentage": 0.0,
            "highest_percentage": 0.0,
            "lowest_percentage": 0.0,
            "std_dev_percentage": 0.0,
            "average_gpa": 0.0,
            "average_gpa_percentage": 0.0,
            "grade_distribution": grade_distribution,
            "subject_stats": [],
            "top_performers": [],
            "at_risk_students": [],
        }

    percentages = [s["overall_percentage"] for s in evaluated]
    gpas = [s["gpa"] for s in evaluated]
    passed_count = sum(1 for s in evaluated if s["overall_status"] == "Pass")
    failed_count = evaluated_count - passed_count

    avg_pct = round(sum(percentages) / evaluated_count, 2)
    avg_gpa = round(sum(gpas) / evaluated_count, 2)

    # Subject-wise aggregation
    subject_buckets: dict[int, dict[str, Any]] = {}
    for student in evaluated:
        for sc in student["scores"]:
            sid = sc["subject_id"]
            if sid not in subject_buckets:
                subject_buckets[sid] = {
                    "subject_id": sid,
                    "subject_code": sc["subject_code"],
                    "subject_name": sc["subject_name"],
                    "max_marks": sc["max_marks"],
                    "passing_marks": sc["passing_marks"],
                    "marks": [],
                    "percentages": [],
                    "passed": 0,
                }
            bucket = subject_buckets[sid]
            bucket["marks"].append(sc["marks_obtained"])
            bucket["percentages"].append(sc["percentage"])
            if sc["passed"]:
                bucket["passed"] += 1

    subject_stats = []
    for bucket in subject_buckets.values():
        count = len(bucket["marks"])
        subject_stats.append({
            "subject_id": bucket["subject_id"],
            "subject_code": bucket["subject_code"],
            "subject_name": bucket["subject_name"],
            "entries": count,
            "max_marks": bucket["max_marks"],
            "average_marks": round(sum(bucket["marks"]) / count, 2),
            "average_percentage": round(sum(bucket["percentages"]) / count, 2),
            "highest_marks": round(max(bucket["marks"]), 2),
            "lowest_marks": round(min(bucket["marks"]), 2),
            "pass_rate": round((bucket["passed"] / count) * 100.0, 2),
        })
    subject_stats.sort(key=lambda x: x["subject_code"])

    ranked_copy = sorted(
        evaluated,
        key=lambda s: (s["rank"] or 9999, -s["overall_percentage"]),
    )
    top_performers = [
        {
            "id": s["id"],
            "roll_number": s["roll_number"],
            "full_name": s["full_name"],
            "class_name": s["class_name"],
            "overall_percentage": s["overall_percentage"],
            "gpa": s["gpa"],
            "overall_grade": s["overall_grade"],
            "rank": s["rank"],
        }
        for s in ranked_copy[:5]
    ]

    at_risk = [
        {
            "id": s["id"],
            "roll_number": s["roll_number"],
            "full_name": s["full_name"],
            "class_name": s["class_name"],
            "overall_percentage": s["overall_percentage"],
            "gpa": s["gpa"],
            "overall_grade": s["overall_grade"],
            "failed_subjects": s["failed_subjects"],
            "overall_status": s["overall_status"],
        }
        for s in evaluated
        if s["overall_status"] == "Fail" or s["overall_percentage"] < 55.0
    ]
    at_risk.sort(key=lambda s: s["overall_percentage"])

    return {
        "total_students": total_students,
        "evaluated_students": evaluated_count,
        "pending_students": total_students - evaluated_count,
        "passed_students": passed_count,
        "failed_students": failed_count,
        "pass_rate": round((passed_count / evaluated_count) * 100.0, 2),
        "average_percentage": avg_pct,
        "median_percentage": _median(percentages),
        "highest_percentage": round(max(percentages), 2),
        "lowest_percentage": round(min(percentages), 2),
        "std_dev_percentage": _std_dev(percentages, avg_pct),
        "average_gpa": avg_gpa,
        "average_gpa_percentage": round((avg_gpa / 4.0) * 100.0, 2),
        "grade_distribution": grade_distribution,
        "subject_stats": subject_stats,
        "top_performers": top_performers,
        "at_risk_students": at_risk,
    }
