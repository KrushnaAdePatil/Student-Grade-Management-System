"""Unit tests for the pure academic grading and statistics engine."""

import unittest

from sgms.grading import (
    assign_ranks,
    compute_class_statistics,
    evaluate_student_profile,
    percentage_to_grade,
)


class TestGradingEngine(unittest.TestCase):
    def test_percentage_to_grade_boundaries(self):
        self.assertEqual(percentage_to_grade(95.0, True)[0], "A+")
        self.assertEqual(percentage_to_grade(90.0, True)[0], "A+")
        self.assertEqual(percentage_to_grade(89.9, True)[0], "A")
        self.assertEqual(percentage_to_grade(80.0, True)[0], "A")
        self.assertEqual(percentage_to_grade(75.0, True)[0], "B+")
        self.assertEqual(percentage_to_grade(70.0, True)[0], "B")
        self.assertEqual(percentage_to_grade(60.0, True)[0], "C+")
        self.assertEqual(percentage_to_grade(50.0, True)[0], "C")
        self.assertEqual(percentage_to_grade(40.0, True)[0], "D")
        self.assertEqual(percentage_to_grade(39.9, True)[0], "F")
        # Even if percentage >= 40, failing passing_marks yields F
        self.assertEqual(percentage_to_grade(45.0, False), ("F", 0.00, "Fail"))

    def test_evaluate_student_weighted_gpa(self):
        student = {"id": 1, "roll_number": "R01", "full_name": "Test Student", "class_name": "A"}
        raw_scores = [
            {
                "id": 10,
                "subject_id": 1,
                "subject_code": "CS101",
                "subject_name": "Algorithms",
                "marks_obtained": 92.0,
                "max_marks": 100.0,
                "passing_marks": 40.0,
                "credits": 4.0,
            },
            {
                "id": 11,
                "subject_id": 2,
                "subject_code": "HS101",
                "subject_name": "Writing",
                "marks_obtained": 72.0,
                "max_marks": 100.0,
                "passing_marks": 40.0,
                "credits": 2.0,
            },
        ]
        result = evaluate_student_profile(student, raw_scores)
        self.assertEqual(result["total_obtained"], 164.0)
        self.assertEqual(result["total_max"], 200.0)
        self.assertEqual(result["overall_percentage"], 82.0)
        # Weighted GPA: (4.0*4 + 3.0*2) / 6 = 22 / 6 = 3.67
        self.assertEqual(result["gpa"], 3.67)
        self.assertEqual(result["gpa_percentage"], 91.75)
        self.assertEqual(result["overall_grade"], "A")
        self.assertEqual(result["overall_status"], "Pass")

    def test_evaluate_student_with_failed_subject(self):
        student = {"id": 2, "roll_number": "R02", "full_name": "Backlog Student", "class_name": "A"}
        raw_scores = [
            {
                "id": 1,
                "subject_id": 1,
                "subject_code": "CS101",
                "subject_name": "Algorithms",
                "marks_obtained": 85.0,
                "max_marks": 100.0,
                "passing_marks": 40.0,
                "credits": 3.0,
            },
            {
                "id": 2,
                "subject_id": 2,
                "subject_code": "MA101",
                "subject_name": "Math",
                "marks_obtained": 32.0,
                "max_marks": 100.0,
                "passing_marks": 40.0,
                "credits": 3.0,
            },
        ]
        result = evaluate_student_profile(student, raw_scores)
        self.assertEqual(result["overall_status"], "Fail")
        self.assertEqual(result["overall_grade"], "F")
        self.assertEqual(result["failed_subjects"], 1)
        self.assertEqual(result["passed_subjects"], 1)

    def test_assign_ranks_and_class_statistics(self):
        s1 = evaluate_student_profile(
            {"id": 1, "roll_number": "R1", "full_name": "Alice", "class_name": "A"},
            [{"id": 1, "subject_id": 1, "subject_code": "S1", "subject_name": "Sub1", "marks_obtained": 90, "max_marks": 100, "passing_marks": 40, "credits": 3}],
        )
        s2 = evaluate_student_profile(
            {"id": 2, "roll_number": "R2", "full_name": "Bob", "class_name": "A"},
            [{"id": 2, "subject_id": 1, "subject_code": "S1", "subject_name": "Sub1", "marks_obtained": 90, "max_marks": 100, "passing_marks": 40, "credits": 3}],
        )
        s3 = evaluate_student_profile(
            {"id": 3, "roll_number": "R3", "full_name": "Cara", "class_name": "A"},
            [{"id": 3, "subject_id": 1, "subject_code": "S1", "subject_name": "Sub1", "marks_obtained": 60, "max_marks": 100, "passing_marks": 40, "credits": 3}],
        )
        evaluated = assign_ranks([s3, s1, s2])
        ranks = {s["full_name"]: s["rank"] for s in evaluated}
        self.assertEqual(ranks["Alice"], 1)
        self.assertEqual(ranks["Bob"], 1)
        self.assertEqual(ranks["Cara"], 3)

        stats = compute_class_statistics(evaluated)
        self.assertEqual(stats["total_students"], 3)
        self.assertEqual(stats["evaluated_students"], 3)
        self.assertEqual(stats["average_percentage"], 80.0)
        self.assertEqual(stats["median_percentage"], 90.0)
        self.assertEqual(stats["highest_percentage"], 90.0)
        self.assertEqual(stats["lowest_percentage"], 60.0)
        self.assertEqual(stats["pass_rate"], 100.0)
        self.assertEqual(stats["grade_distribution"]["A+"], 2)
        self.assertEqual(stats["grade_distribution"]["C+"], 1)


if __name__ == "__main__":
    unittest.main()
