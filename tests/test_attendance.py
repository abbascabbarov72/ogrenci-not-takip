"""Devamsızlık takibi ve devamsızlıktan kalma işaretlemesi (#16)."""

import pytest

from app.config import ABSENCE_LETTER, MAX_ABSENT_WEEKS, TERM_WEEKS
from app.errors import NotFoundError, ValidationError
from app.services.attendance_service import AttendanceService, is_over_limit, parse_week
from app.services.semester_service import SemesterService


@pytest.fixture()
def attendance(db):
    return AttendanceService(db)


def _absent(attendance, sample, weeks):
    for week in range(1, weeks + 1):
        attendance.record(sample.student.id, sample.course.id, week, present=False)


def test_rules_are_14_weeks_and_4_absences():
    assert TERM_WEEKS == 14
    assert MAX_ABSENT_WEEKS == 4


@pytest.mark.parametrize("weeks, expected", [(0, False), (3, False), (4, False),
                                             (5, True), (14, True)])
def test_limit_boundary(weeks, expected):
    assert is_over_limit(weeks) is expected


@pytest.mark.parametrize("value", ["1", "14", 7, " 3 "])
def test_valid_weeks(value):
    assert 1 <= parse_week(value) <= 14


@pytest.mark.parametrize("value", ["0", "15", "-1", "abc", "", None, "2.5"])
def test_invalid_weeks_rejected(value):
    with pytest.raises(ValidationError, match="Hafta"):
        parse_week(value)


def test_record_and_count(sample, attendance):
    attendance.record(sample.student.id, sample.course.id, 1, present=False)
    attendance.record(sample.student.id, sample.course.id, 2, present=True)
    assert attendance.absent_weeks(sample.student.id, sample.course.id) == 1
    # Aynı hafta tekrar yazılırsa güncellenir, çift kayıt oluşmaz.
    attendance.record(sample.student.id, sample.course.id, 1, present=True)
    assert attendance.absent_weeks(sample.student.id, sample.course.id) == 0
    assert attendance.week_marks(sample.course.id, 1) == {sample.student.id: True}


def test_record_requires_enrollment(sample, student_service, attendance):
    other = student_service.add("2026099", "Ali", "Veli")
    with pytest.raises(ValidationError, match="kayıtlı değil"):
        attendance.record(other.id, sample.course.id, 1, present=False)


def test_unknown_course_rejected(attendance):
    with pytest.raises(NotFoundError):
        attendance.record(1, 999, 1, present=False)
    with pytest.raises(NotFoundError):
        attendance.course_summary(999)


def test_record_week_marks_everyone(sample, student_service, grade_service, attendance):
    second = student_service.add("2026002", "Ahmet", "Demir")
    grade_service.add(second.id, sample.course.id, "Vize", 50)
    count = attendance.record_week(sample.course.id, 3, absent_ids=[second.id])
    assert count == 2
    assert attendance.week_marks(sample.course.id, 3) == {sample.student.id: True,
                                                          second.id: False}


def test_record_week_rejects_unenrolled_absentee(sample, student_service, attendance):
    other = student_service.add("2026099", "Ali", "Veli")
    with pytest.raises(ValidationError, match="kayıtlı olmayan"):
        attendance.record_week(sample.course.id, 1, absent_ids=[other.id])


def test_four_absences_still_pass(sample, grade_service, attendance):
    _absent(attendance, sample, MAX_ABSENT_WEEKS)
    assert not attendance.is_over_limit(sample.student.id, sample.course.id)
    course = next(c for c in grade_service.student_report(sample.student.id).courses
                  if c.course_id == sample.course.id)
    assert course.letter == "DC" and course.passed and not course.absence_fail


def test_fifth_absence_flags_student_and_fails_course(sample, grade_service, attendance):
    _absent(attendance, sample, MAX_ABSENT_WEEKS + 1)
    assert attendance.is_over_limit(sample.student.id, sample.course.id)
    flagged = attendance.flagged(sample.course.id)
    assert [row.student.id for row in flagged] == [sample.student.id]
    assert flagged[0].status == "Devamsızlıktan Kaldı" and flagged[0].absent_weeks == 5

    report = grade_service.student_report(sample.student.id)
    course = next(c for c in report.courses if c.course_id == sample.course.id)
    assert course.letter == ABSENCE_LETTER and course.point == 0.0
    assert not course.passed and course.status == "Devamsızlıktan Kaldı"
    assert report.status == "Kaldı" and report.failed_count == 1
    # GNO: BIL101 (4 kredi) 0.0, MAT101 (4 kredi) AA 4.0 -> 2.0
    assert report.gpa == 2.0
    assert attendance.over_limit_courses(sample.student.id) == {sample.course.id}


def test_course_sheet_shows_absence_failure(sample, grade_service, attendance):
    _absent(attendance, sample, 5)
    row = grade_service.course_sheet(sample.course.id)[0]
    assert row.letter == ABSENCE_LETTER and row.status == "Devamsızlıktan Kaldı"


def test_absence_in_other_course_does_not_affect(sample, grade_service, attendance):
    for week in range(1, 6):
        attendance.record(sample.student.id, sample.other_course.id, week, present=False)
    course = next(c for c in grade_service.student_report(sample.student.id).courses
                  if c.course_id == sample.course.id)
    assert course.passed


def test_summary_counts_recorded_weeks(sample, attendance):
    attendance.record(sample.student.id, sample.course.id, 1, present=True)
    attendance.record(sample.student.id, sample.course.id, 2, present=False)
    row = attendance.course_summary(sample.course.id)[0]
    assert (row.recorded_weeks, row.absent_weeks, row.over_limit) == (2, 1, False)
    assert row.weeks == {1: True, 2: False}


def test_closed_semester_blocks_attendance(sample, db, attendance):
    SemesterService(db).close("2026-Güz")
    with pytest.raises(ValidationError, match="kapatılmıştır"):
        attendance.record(sample.student.id, sample.course.id, 1, present=False)
    with pytest.raises(ValidationError, match="kapatılmıştır"):
        attendance.record_week(sample.course.id, 1, [])


def test_attendance_deleted_with_student(sample, db, student_service, attendance):
    attendance.record(sample.student.id, sample.course.id, 1, present=False)
    student_service.delete(sample.student.id)
    assert db.query_one("SELECT COUNT(*) AS n FROM attendance")["n"] == 0
