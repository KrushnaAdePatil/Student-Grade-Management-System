"""End-to-end integration tests for authentication, CRUD APIs, pages, and exports."""

import io
import unittest

from openpyxl import load_workbook

from config import TestConfig
from sgms import create_app


class TestSGMSIntegration(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig, seed_data=True)
        self.client = self.app.test_client()

    def _login(self):
        return self.client.post(
            "/login",
            data={
                "username": TestConfig.DEFAULT_ADMIN_USERNAME,
                "password": TestConfig.DEFAULT_ADMIN_PASSWORD,
            },
            follow_redirects=True,
        )

    def test_auth_protection_and_login(self):
        # Unauthenticated API call returns 401
        res_api = self.client.get("/api/students")
        self.assertEqual(res_api.status_code, 401)

        # Unauthenticated web page redirects to login
        res_web = self.client.get("/dashboard")
        self.assertEqual(res_web.status_code, 302)
        self.assertIn("/login", res_web.headers["Location"])

        # Wrong password fails
        bad_login = self.client.post("/login", data={"username": "admin", "password": "wrong"})
        self.assertEqual(bad_login.status_code, 200)
        self.assertIn(b"Invalid username or password", bad_login.data)

        # Valid login reaches dashboard
        good_login = self._login()
        self.assertEqual(good_login.status_code, 200)
        self.assertIn(b"Academic Overview", good_login.data)

    def test_all_portal_pages_render_cleanly(self):
        self._login()
        for path in [
            "/dashboard",
            "/students",
            "/students/1",
            "/scores",
            "/subjects",
            "/analytics",
            "/students/1/report-card",
        ]:
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200, f"Failed rendering {path}")

    def test_student_subject_score_crud_and_validation(self):
        self._login()

        # 1. Create student
        create_st = self.client.post(
            "/api/students",
            json={
                "roll_number": "CS26-999",
                "full_name": "Kiran Deshmukh",
                "class_name": "CS-III-A",
                "email": "kiran@horizon.edu",
            },
        )
        self.assertEqual(create_st.status_code, 201)
        student_id = create_st.get_json()["student"]["id"]

        # Duplicate roll number rejected with 409
        dup_st = self.client.post(
            "/api/students",
            json={
                "roll_number": "CS26-999",
                "full_name": "Duplicate",
                "class_name": "CS-III-A",
            },
        )
        self.assertEqual(dup_st.status_code, 409)

        # 2. Update student
        upd_st = self.client.put(
            f"/api/students/{student_id}",
            json={
                "roll_number": "CS26-999",
                "full_name": "Kiran R. Deshmukh",
                "class_name": "CS-III-A",
                "notes": "Honors Candidate",
            },
        )
        self.assertEqual(upd_st.status_code, 200)
        self.assertEqual(upd_st.get_json()["student"]["full_name"], "Kiran R. Deshmukh")

        # 3. Create subject & reject invalid passing marks
        bad_sub = self.client.post(
            "/api/subjects",
            json={"subject_code": "CS999", "subject_name": "Invalid", "max_marks": 50, "passing_marks": 60},
        )
        self.assertEqual(bad_sub.status_code, 400)

        good_sub = self.client.post(
            "/api/subjects",
            json={"subject_code": "CS401", "subject_name": "Machine Learning", "max_marks": 100, "passing_marks": 40, "credits": 4},
        )
        self.assertEqual(good_sub.status_code, 201)
        subject_id = good_sub.get_json()["subject"]["id"]

        # 4. Score validation (exceeding max_marks rejected)
        bad_score = self.client.post(
            "/api/scores",
            json={"student_id": student_id, "subject_id": subject_id, "marks_obtained": 105},
        )
        self.assertEqual(bad_score.status_code, 400)

        # Add valid score
        add_score = self.client.post(
            "/api/scores",
            json={"student_id": student_id, "subject_id": subject_id, "marks_obtained": 92, "remarks": "Great work"},
        )
        self.assertEqual(add_score.status_code, 201)
        st_after_add = add_score.get_json()["student"]
        self.assertEqual(st_after_add["overall_grade"], "A+")
        self.assertEqual(st_after_add["gpa"], 4.0)
        score_id = st_after_add["scores"][0]["id"]

        # Update score
        upd_score = self.client.put(
            f"/api/scores/{score_id}",
            json={"marks_obtained": 76, "remarks": "Re-evaluated"},
        )
        self.assertEqual(upd_score.status_code, 200)
        self.assertEqual(upd_score.get_json()["student"]["overall_grade"], "B+")

        # Delete score
        del_score = self.client.delete(f"/api/scores/{score_id}")
        self.assertEqual(del_score.status_code, 200)
        self.assertEqual(del_score.get_json()["student"]["subject_count"], 0)

        # Bulk save & clear
        bulk_res = self.client.post(
            "/api/scores/bulk",
            json={
                "student_id": student_id,
                "entries": [
                    {"subject_id": subject_id, "marks_obtained": 84, "remarks": "Bulk entry"}
                ],
            },
        )
        self.assertEqual(bulk_res.status_code, 200)
        self.assertEqual(bulk_res.get_json()["student"]["subject_count"], 1)
        self.assertEqual(bulk_res.get_json()["student"]["overall_grade"], "A")

        bulk_clear = self.client.post(
            "/api/scores/bulk",
            json={
                "student_id": student_id,
                "entries": [{"subject_id": subject_id, "marks_obtained": ""}],
            },
        )
        self.assertEqual(bulk_clear.status_code, 200)
        self.assertEqual(bulk_clear.get_json()["student"]["subject_count"], 0)

        # Delete subject & student
        self.assertEqual(self.client.delete(f"/api/subjects/{subject_id}").status_code, 200)
        self.assertEqual(self.client.delete(f"/api/students/{student_id}").status_code, 200)

    def test_pdf_excel_and_csv_exports(self):
        self._login()

        # PDF Report Card
        pdf_res = self.client.get("/api/students/1/report-card.pdf")
        self.assertEqual(pdf_res.status_code, 200)
        self.assertEqual(pdf_res.mimetype, "application/pdf")
        self.assertTrue(pdf_res.data.startswith(b"%PDF-"))

        # Excel Gradebook
        xlsx_res = self.client.get("/api/export/excel")
        self.assertEqual(xlsx_res.status_code, 200)
        wb = load_workbook(io.BytesIO(xlsx_res.data))
        self.assertEqual(wb.sheetnames, ["Student Summary", "Subject Marks Matrix", "Class Statistics"])
        self.assertGreater(wb["Student Summary"].max_row, 2)

        # CSV Export
        csv_res = self.client.get("/api/export/csv")
        self.assertEqual(csv_res.status_code, 200)
        csv_text = csv_res.data.decode("utf-8-sig")
        self.assertIn("Roll Number", csv_text)
        self.assertIn("CS26-001", csv_text)


if __name__ == "__main__":
    unittest.main()
