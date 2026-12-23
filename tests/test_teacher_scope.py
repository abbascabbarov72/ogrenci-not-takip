"""Öğretmenin yalnızca kendi derslerini ve öğrencilerini görmesi (FR-86)."""

from types import SimpleNamespace

import pytest
from openpyxl import load_workbook

from app.services.auth_service import AuthService
from app.services.enrollment_service import EnrollmentService


@pytest.fixture
def school(db, course_service, student_service, grade_service):
    auth, enrollment_service = AuthService(db), EnrollmentService(db)
    ayse = auth.create_teacher("ayse.kaya", "Ayşe Kaya", "Sifre2026")
    kemal = auth.create_teacher("kemal.oz", "Kemal Öz", "Sifre2026")
    vt = course_service.add("BIL203", "Veri Tabanı", 3, "", "2025-Güz", ayse.id)
    alg = course_service.add("BIL205", "Algoritmalar", 4, "", "2026-Bahar", kemal.id)
    free = course_service.add("FIZ101", "Fizik", 3)
    both = student_service.add("2026001", "Elif", "Yılmaz")
    other = student_service.add("2026002", "Can", "Demir")
    for student, course in ((both, vt), (both, alg), (other, alg)):
        enrollment_service.enroll(student.id, course.id)
    grade_service.add(both.id, vt.id, "Vize", 90)
    grade_service.add(both.id, alg.id, "Vize", 20)
    grade_service.add(other.id, alg.id, "Vize", 70)
    return SimpleNamespace(ayse=ayse, kemal=kemal, vt=vt, free=free, both=both)


def test_teacher_sees_only_assigned_courses(school, course_service):
    assert [c.code for c in course_service.for_teacher(school.ayse.id)] == ["BIL203"]
    assert course_service.for_teacher(school.ayse.id, "2026-Bahar") == []
    assert course_service.semesters(school.ayse.id) == ["2025-Güz"]
    assert course_service.semesters() == ["2025-Güz", "2026-Bahar"]
    # Sorumlusu olmayan ders hiçbir öğretmende görünmez.
    assert [c.code for c in course_service.for_teacher(None)] == ["FIZ101"]


def test_summary_and_stats_are_limited_to_own_courses(school, grade_service):
    rows = grade_service.class_summary(school.ayse.id)
    assert [(r.student_no, r.course_count, r.failed_count) for r in rows] == [("2026001", 1, 0)]
    assert len(grade_service.class_summary()) == 2
    stats = grade_service.teacher_stats(school.ayse.id)
    assert (stats["students"], stats["courses"], stats["grades"]) == (1, 1, 1)
    assert stats["average_gpa"] == rows[0].gpa
    assert {r["course_code"] for r in grade_service.recent_for_teacher(school.ayse.id)} == {
        "BIL203"}


def test_reports_hide_other_teachers_courses(school, report_service, tmp_path):
    sid, ayse = school.both.id, school.ayse
    outputs = [
        report_service.student_preview(sid, ayse),
        report_service.student_csv(sid, tmp_path / "k.csv", ayse).read_text("utf-8-sig"),
        report_service.class_preview(ayse),
        report_service.class_csv(tmp_path / "s.csv", ayse).read_text("utf-8-sig"),
    ]
    for path in (report_service.student_xlsx(sid, tmp_path / "k.xlsx", ayse),
                 report_service.class_xlsx(tmp_path / "s.xlsx", ayse)):
        outputs.append(str([list(sheet.iter_rows(values_only=True))
                            for sheet in load_workbook(path)]))
    for text in outputs:
        assert "Yalnızca Ayşe Kaya" in text  # kısmi rapor olduğu yazılır
        assert "BIL205" not in text and "2026002" not in text
        assert "Ders Ort" in text and "GNO" not in text  # GNO tüm dersleri kapsar
    assert report_service.student_pdf(sid, tmp_path / "k.pdf", ayse).stat().st_size > 0
    assert report_service.class_pdf(tmp_path / "s.pdf", ayse).stat().st_size > 0
    # Öğrenci İşleri tam raporu alır.
    full = report_service.student_preview(sid)
    assert "BIL203" in full and "BIL205" in full and "Kapsam" not in full and "GNO:" in full
