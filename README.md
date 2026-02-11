# GradePulse — Student Grade Management System (SGMS)

A full-stack Python web application for managing student academic profiles, multi-subject score entries, automated GPA/grade computations, class-wide statistical analytics, and printable/exportable performance report cards.

---

## Key Features

1. **Student Profile Management (Full CRUD)**
   - Create, search, filter by class/section, update, and delete student profiles.
   - Tracks Roll Number (unique), contact details, department, guardian information, academic status, and faculty remarks.
   - Pre-seeded with a realistic 12-student, 6-subject academic cohort on first launch.

2. **Multi-Subject Score & Marks Administration**
   - Add, update, and delete individual subject score entries from a student's profile.
   - **Bulk Score Entry Matrix** (`/scores`) to enter or update marks across all subjects for a student at once with live client-side grade/percentage previews.
   - Strict server-side validation ensures marks stay within `0` and each subject's configured `max_marks`.
   - Configurable **Subjects & Credits** module (`/subjects`) to add/edit/delete subjects, credit weights, max marks, and passing marks.

3. **Automated Grading & Class Statistics Engine (`sgms/grading.py`)**
   - **Per-Subject Calculations**: Percentage, Letter Grade (`A+` to `F`), Grade Points (`4.00` scale), and Pass/Fail status.
   - **Per-Student Calculations**: Total Marks Obtained / Maximum, Overall Percentage, Credit-Weighted GPA (`4.00` scale), GPA Percentage equivalent, Academic Standing, and Class Rank.
   - **Class-Wide Analytics**: Cohort Mean, Median, Standard Deviation, Highest/Lowest score, Pass Rate, Grade Distribution histogram, Subject-wise averages & pass rates, Top Performers leaderboard, and Academic Support Watchlist.

4. **Printable & Exportable Report Cards**
   - **Printable Report Card View** (`/students/<id>/report-card`) with `@media print` CSS formatting for clean A4/Letter printing or browser PDF saving.
   - **Official PDF Report Card Download** (`/api/students/<id>/report-card.pdf`) generated server-side via ReportLab.
   - **Excel Gradebook Export** (`/api/export/excel`) generating a 3-sheet `.xlsx` workbook (Student Summary, Subject Marks Matrix, Class Statistics).
   - **CSV Grade Export** (`/api/export/csv`) for spreadsheet compatibility.

5. **Administrator Authentication**
   - Session-based admin login backed by Werkzeug PBKDF2 password hashing (`sgms/auth.py`).
   - Demo credentials (`admin` / `admin123`) with a convenient one-click Auto-Fill option on the sign-in screen.

---

## Project Architecture

```text
Student Grade Management System/
├── app.py                  # Flask WSGI entry point
├── run.py                  # User-friendly CLI launcher
├── config.py               # Environment & institutional settings
├── requirements.txt        # Python dependencies
├── data/                   # Auto-created SQLite database directory
├── sgms/
│   ├── __init__.py         # Flask application factory
│   ├── auth.py             # Admin authentication & route decorators
│   ├── database.py         # SQLite schema, connection management, CRUD & seed data
│   ├── grading.py          # Pure grading, GPA, ranking, and statistics engine
│   ├── exports.py          # ReportLab PDF, OpenPyXL Excel, and CSV generators
│   ├── routes/
│   │   ├── web.py          # HTML portal & printable report card views
│   │   └── api.py          # RESTful JSON API & file download endpoints
│   ├── static/
│   │   ├── css/styles.css  # Responsive UI & print-ready stylesheet
│   │   └── js/app.js       # Frontend modal, form, and fetch handlers
│   └── templates/          # Jinja2 HTML templates
└── tests/
    ├── test_grading.py     # Unit tests for grading formulas & class statistics
    └── test_api.py         # Integration tests for auth, CRUD, validation & exports
```

---

## Grading Scale

| Percentage Band | Letter Grade | Grade Points (4.0) | Classification |
|---|---|---|---|
| 90% – 100% | `A+` | 4.00 | Outstanding |
| 80% – 89.99% | `A` | 3.70 | Excellent |
| 75% – 79.99% | `B+` | 3.30 | Very Good |
| 70% – 74.99% | `B` | 3.00 | Good |
| 60% – 69.99% | `C+` | 2.50 | Above Average |
| 50% – 59.99% | `C` | 2.00 | Average |
| 40% – 49.99% | `D` | 1.00 | Pass |
| < 40% (or `< passing_marks`) | `F` | 0.00 | Fail |

- **Weighted GPA**: $\frac{\sum (\text{Grade Points}_i \times \text{Credits}_i)}{\sum \text{Credits}_i}$
- **GPA Percentage**: $\left(\frac{\text{GPA}}{4.00}\right) \times 100\%$

---

## Quick Start

1. **Install dependencies** (if not already installed):
   ```bash
   pip install -r requirements.txt
   ```

2. **Launch the application**:
   ```bash
   python run.py
   ```
   The app opens automatically at `http://127.0.0.1:5000`.
   - **Username**: `admin`
   - **Password**: `admin123`

3. **Run the automated test suite**:
   ```bash
   python -m unittest discover -s tests -v
   ```
