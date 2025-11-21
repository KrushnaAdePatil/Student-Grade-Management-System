"""Report card PDF, Excel gradebook, and CSV export generators."""

from __future__ import annotations

import csv
import io
from datetime import datetime
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from sgms.grading import GRADE_SCALE


def generate_student_report_pdf(
    student: dict[str, Any],
    class_stats: dict[str, Any],
    institution_name: str,
    institution_subtitle: str,
) -> bytes:
    """Generate an official, single-page-ready PDF performance report card."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"Report Card - {student['roll_number']} - {student['full_name']}",
    )

    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0F172A")
    slate = colors.HexColor("#475569")
    accent = colors.HexColor("#2563EB")
    light_bg = colors.HexColor("#F8FAFC")
    border_col = colors.HexColor("#CBD5E1")
    pass_col = colors.HexColor("#15803D")
    fail_col = colors.HexColor("#B91C1C")

    header_title = ParagraphStyle(
        "HeaderTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=15,
        textColor=colors.white,
        leading=19,
    )
    header_sub = ParagraphStyle(
        "HeaderSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        textColor=colors.HexColor("#CBD5E1"),
        leading=12,
    )
    section_heading = ParagraphStyle(
        "SectionHeading",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        textColor=navy,
        spaceBefore=8,
        spaceAfter=4,
    )
    small_text = ParagraphStyle(
        "SmallText",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        textColor=slate,
        leading=11,
    )

    elements: list[Any] = []

    # 1. Institution Header Banner
    banner_table = Table(
        [
            [
                Paragraph(
                    f"{institution_name}<br/><font size='9' color='#CBD5E1'>{institution_subtitle}</font>",
                    header_title,
                ),
                Paragraph(
                    f"<b>OFFICIAL REPORT CARD</b><br/>"
                    f"<font size='8.5' color='#E2E8F0'>Academic Year: {student.get('academic_year', '2026-2027')}<br/>"
                    f"Issued: {datetime.now().strftime('%d %b %Y')}</font>",
                    ParagraphStyle(
                        "RightHeader",
                        parent=header_sub,
                        alignment=2,
                        textColor=colors.white,
                    ),
                ),
            ]
        ],
        colWidths=[115 * mm, 63 * mm],
    )
    banner_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), navy),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, -1), 11),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 11),
            ]
        )
    )
    elements.append(banner_table)
    elements.append(Spacer(1, 8))

    # 2. Student Profile Details
    rank_label = f"#{student['rank']}" if student.get("rank") else "N/A"
    profile_data = [
        [
            Paragraph(f"<b>Student Name:</b> {student['full_name']}", small_text),
            Paragraph(f"<b>Roll Number:</b> {student['roll_number']}", small_text),
        ],
        [
            Paragraph(f"<b>Class / Section:</b> {student['class_name']}", small_text),
            Paragraph(f"<b>Department:</b> {student.get('department', 'N/A')}", small_text),
        ],
        [
            Paragraph(f"<b>Email:</b> {student.get('email') or 'N/A'}", small_text),
            Paragraph(f"<b>Class Rank:</b> {rank_label}", small_text),
        ],
        [
            Paragraph(f"<b>Guardian:</b> {student.get('guardian_name') or 'N/A'}", small_text),
            Paragraph(f"<b>Standing:</b> {student['academic_standing']}", small_text),
        ],
    ]
    profile_table = Table(profile_data, colWidths=[95 * mm, 83 * mm])
    profile_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), light_bg),
                ("BOX", (0, 0), (-1, -1), 0.6, border_col),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(profile_table)
    elements.append(Spacer(1, 8))

    # 3. KPI Summary Strip
    status_color = "#15803D" if student["overall_status"] == "Pass" else "#B91C1C"
    kpi_data = [
        [
            Paragraph("<b>TOTAL MARKS</b>", small_text),
            Paragraph("<b>PERCENTAGE</b>", small_text),
            Paragraph("<b>GPA (4.0 SCALE)</b>", small_text),
            Paragraph("<b>GPA %</b>", small_text),
            Paragraph("<b>GRADE</b>", small_text),
            Paragraph("<b>RESULT</b>", small_text),
        ],
        [
            Paragraph(f"<b>{student['total_obtained']:.0f} / {student['total_max']:.0f}</b>", section_heading),
            Paragraph(f"<b>{student['overall_percentage']:.2f}%</b>", section_heading),
            Paragraph(f"<b>{student['gpa']:.2f}</b>", section_heading),
            Paragraph(f"<b>{student['gpa_percentage']:.1f}%</b>", section_heading),
            Paragraph(f"<b><font color='#2563EB'>{student['overall_grade']}</font></b>", section_heading),
            Paragraph(f"<b><font color='{status_color}'>{student['overall_status'].upper()}</font></b>", section_heading),
        ],
    ]
    kpi_table = Table(kpi_data, colWidths=[33 * mm, 29 * mm, 31 * mm, 25 * mm, 25 * mm, 35 * mm])
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EFF6FF")),
                ("BACKGROUND", (0, 1), (-1, 1), colors.white),
                ("BOX", (0, 0), (-1, -1), 0.8, accent),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#DBEAFE")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(kpi_table)
    elements.append(Spacer(1, 6))

    # 4. Subject Marks Table
    elements.append(Paragraph("Subject-Wise Academic Breakdown", section_heading))
    table_rows: list[list[Any]] = [
        ["Code", "Subject Title", "Cr.", "Max", "Pass", "Obtained", "%", "Grade", "Pts", "Status"]
    ]

    for sc in student["scores"]:
        status_cell = Paragraph(
            f"<b><font color='{'#15803D' if sc['passed'] else '#B91C1C'}'>{sc['status']}</font></b>",
            small_text,
        )
        table_rows.append(
            [
                sc["subject_code"],
                Paragraph(sc["subject_name"], small_text),
                f"{sc['credits']:.0f}",
                f"{sc['max_marks']:.0f}",
                f"{sc['passing_marks']:.0f}",
                f"{sc['marks_obtained']:.1f}",
                f"{sc['percentage']:.1f}%",
                sc["letter_grade"],
                f"{sc['grade_points']:.2f}",
                status_cell,
            ]
        )

    if not student["scores"]:
        table_rows.append(["-", "No subject scores recorded yet.", "-", "-", "-", "-", "-", "-", "-", "-"])

    scores_table = Table(
        table_rows,
        colWidths=[16 * mm, 56 * mm, 10 * mm, 13 * mm, 13 * mm, 18 * mm, 15 * mm, 13 * mm, 11 * mm, 13 * mm],
    )
    scores_style = [
        ("BACKGROUND", (0, 0), (-1, 0), navy),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ALIGN", (2, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BOX", (0, 0), (-1, -1), 0.6, border_col),
        ("INNERGRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#E2E8F0")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    for idx in range(1, len(table_rows)):
        if idx % 2 == 0:
            scores_style.append(("BACKGROUND", (0, idx), (-1, idx), light_bg))
    scores_table.setStyle(TableStyle(scores_style))
    elements.append(scores_table)
    elements.append(Spacer(1, 8))

    # 5. Class Benchmark Comparison
    elements.append(Paragraph("Class Cohort Benchmark", section_heading))
    bench_data = [
        [
            Paragraph(f"<b>Student Percentage:</b> {student['overall_percentage']:.2f}%", small_text),
            Paragraph(f"<b>Class Average:</b> {class_stats['average_percentage']:.2f}%", small_text),
            Paragraph(f"<b>Class Highest:</b> {class_stats['highest_percentage']:.2f}%", small_text),
            Paragraph(f"<b>Class Pass Rate:</b> {class_stats['pass_rate']:.1f}%", small_text),
        ]
    ]
    bench_table = Table(bench_data, colWidths=[45 * mm, 45 * mm, 44 * mm, 44 * mm])
    bench_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), light_bg),
                ("BOX", (0, 0), (-1, -1), 0.5, border_col),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    elements.append(bench_table)
    elements.append(Spacer(1, 8))

    # 6. Grading Scale & Signatures
    scale_text = " | ".join(
        f"{band['grade']} (≥{int(band['min_pct'])}% = {band['points']:.1f})"
        for band in GRADE_SCALE[:-1]
    ) + " | F (<40% or Below Pass Marks = 0.0)"
    elements.append(Paragraph(f"<b>Grading Scale:</b> {scale_text}", small_text))
    if student.get("notes"):
        elements.append(Spacer(1, 4))
        elements.append(Paragraph(f"<b>Administrator Remarks:</b> {student['notes']}", small_text))

    elements.append(Spacer(1, 18))
    sig_table = Table(
        [
            [
                Paragraph("___________________________<br/>Class Advisor / Examiner", small_text),
                Paragraph("___________________________<br/>Controller of Examinations", small_text),
                Paragraph("___________________________<br/>Parent / Guardian", small_text),
            ]
        ],
        colWidths=[60 * mm, 60 * mm, 58 * mm],
    )
    sig_table.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    elements.append(sig_table)

    doc.build(elements)
    return buffer.getvalue()


def generate_class_excel(
    students: list[dict[str, Any]],
    subjects: list[dict[str, Any]],
    class_stats: dict[str, Any],
    class_label: str = "All Classes",
) -> bytes:
    """Export comprehensive class gradebook, score matrix, and statistics as an XLSX workbook."""
    wb = Workbook()

    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    subheader_fill = PatternFill(start_color="EFF6FF", end_color="EFF6FF", fill_type="solid")
    bold_font = Font(bold=True)

    # Sheet 1: Student Summary
    ws_summary = wb.active
    ws_summary.title = "Student Summary"
    summary_headers = [
        "Rank",
        "Roll Number",
        "Full Name",
        "Class",
        "Department",
        "Subjects",
        "Total Obtained",
        "Total Max",
        "Percentage (%)",
        "GPA (4.0)",
        "GPA %",
        "Overall Grade",
        "Status",
        "Academic Standing",
    ]
    ws_summary.append(summary_headers)
    for col_idx in range(1, len(summary_headers) + 1):
        cell = ws_summary.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for s in sorted(students, key=lambda x: (x["rank"] or 9999, x["roll_number"])):
        ws_summary.append(
            [
                s["rank"] or "-",
                s["roll_number"],
                s["full_name"],
                s["class_name"],
                s["department"],
                s["subject_count"],
                s["total_obtained"],
                s["total_max"],
                s["overall_percentage"],
                s["gpa"],
                s["gpa_percentage"],
                s["overall_grade"],
                s["overall_status"],
                s["academic_standing"],
            ]
        )

    ws_summary.freeze_panes = "A2"
    _autofit_columns(ws_summary)

    # Sheet 2: Subject Marks Matrix
    ws_matrix = wb.create_sheet("Subject Marks Matrix")
    matrix_headers = ["Roll Number", "Full Name", "Class"] + [
        f"{sub['subject_code']} ({sub['subject_name']})" for sub in subjects
    ] + ["Total", "Percentage %", "GPA"]
    ws_matrix.append(matrix_headers)
    for col_idx in range(1, len(matrix_headers) + 1):
        cell = ws_matrix.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for s in students:
        score_by_sub = {sc["subject_id"]: sc for sc in s["scores"]}
        row = [s["roll_number"], s["full_name"], s["class_name"]]
        for sub in subjects:
            sc = score_by_sub.get(sub["id"])
            row.append(f"{sc['marks_obtained']:.1f} ({sc['letter_grade']})" if sc else "-")
        row.extend([s["total_obtained"], s["overall_percentage"], s["gpa"]])
        ws_matrix.append(row)

    ws_matrix.freeze_panes = "A2"
    _autofit_columns(ws_matrix)

    # Sheet 3: Class Statistics
    ws_stats = wb.create_sheet("Class Statistics")
    ws_stats.append(["Metric", f"Value ({class_label})"])
    ws_stats["A1"].fill = header_fill
    ws_stats["A1"].font = header_font
    ws_stats["B1"].fill = header_fill
    ws_stats["B1"].font = header_font

    stat_rows = [
        ("Total Students", class_stats["total_students"]),
        ("Evaluated Students", class_stats["evaluated_students"]),
        ("Passed Students", class_stats["passed_students"]),
        ("Failed Students", class_stats["failed_students"]),
        ("Pass Rate (%)", class_stats["pass_rate"]),
        ("Class Mean Percentage (%)", class_stats["average_percentage"]),
        ("Class Median Percentage (%)", class_stats["median_percentage"]),
        ("Highest Percentage (%)", class_stats["highest_percentage"]),
        ("Lowest Percentage (%)", class_stats["lowest_percentage"]),
        ("Std. Deviation (%)", class_stats["std_dev_percentage"]),
        ("Average GPA (4.0 Scale)", class_stats["average_gpa"]),
        ("Average GPA Percentage (%)", class_stats["average_gpa_percentage"]),
    ]
    for metric, val in stat_rows:
        ws_stats.append([metric, val])

    ws_stats.append([])
    ws_stats.append(["Grade", "Student Count"])
    grade_header_row = ws_stats.max_row
    for col in (1, 2):
        ws_stats.cell(row=grade_header_row, column=col).fill = subheader_fill
        ws_stats.cell(row=grade_header_row, column=col).font = bold_font

    for grade, cnt in class_stats["grade_distribution"].items():
        ws_stats.append([grade, cnt])

    _autofit_columns(ws_stats)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def generate_class_csv(students: list[dict[str, Any]]) -> bytes:
    """Export student academic summaries as UTF-8 CSV (with BOM for Excel compatibility)."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "Rank",
            "Roll Number",
            "Full Name",
            "Email",
            "Class",
            "Department",
            "Subjects Evaluated",
            "Total Marks Obtained",
            "Total Maximum Marks",
            "Overall Percentage (%)",
            "GPA (4.0)",
            "GPA Percentage (%)",
            "Overall Grade",
            "Result Status",
            "Academic Standing",
        ]
    )
    for s in sorted(students, key=lambda x: (x["rank"] or 9999, x["roll_number"])):
        writer.writerow(
            [
                s["rank"] or "",
                s["roll_number"],
                s["full_name"],
                s["email"],
                s["class_name"],
                s["department"],
                s["subject_count"],
                s["total_obtained"],
                s["total_max"],
                s["overall_percentage"],
                s["gpa"],
                s["gpa_percentage"],
                s["overall_grade"],
                s["overall_status"],
                s["academic_standing"],
            ]
        )
    return buffer.getvalue().encode("utf-8-sig")


def _autofit_columns(ws: Any) -> None:
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val = str(cell.value or "")
            if len(val) > max_len:
                max_len = len(val)
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 42)
