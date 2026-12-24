"""Dönem bazlı filtreleme ve dönem sonu kapanışı (#14)."""

import sqlite3

import pytest

from app.database import MIGRATION_V2, SCHEMA, SCHEMA_VERSION, Database
from app.errors import NotFoundError, ValidationError
from app.services.course_service import CourseService
from app.services.semester_service import SemesterService


@pytest.fixture()
def semester_service(db):
    return SemesterService(db)


def test_schema_has_semesters_table(db):
    assert db.schema_version == SCHEMA_VERSION >= 3
    tables = {r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "semesters" in tables


def test_semesters_listed_from_courses(sample, course_service, semester_service):
    course_service.add("FIZ101", "Fizik I", 3, "", "2026-Bahar")
    semesters = semester_service.list()
    assert [s.name for s in semesters] == ["2026-Bahar", "2026-Güz"]
    guz = semester_service.get("2026-Güz")
    assert guz.course_count == 2 and not guz.closed and guz.status == "Açık"


def test_teacher_courses_filtered_by_semester(sample, course_service):
    course_service.add("FIZ101", "Fizik I", 3, "", "2026-Bahar")
    assert [c.code for c in course_service.for_teacher(None, "2026-Bahar")] == ["FIZ101"]
    assert {c.code for c in course_service.for_teacher(None, "2026-Güz")} == {"BIL101", "MAT101"}
    assert len(course_service.for_teacher(None, "")) == 3


def test_unknown_semester_rejected(semester_service):
    with pytest.raises(NotFoundError):
        semester_service.close("1999-Güz")


def test_close_blocks_add_update_delete(sample, grade_service, semester_service):
    grade = grade_service.list_by_course(sample.course.id)[0]
    closed = semester_service.close("2026-Güz")
    assert closed.closed and closed.closed_at and closed.status == "Kapalı"
    assert semester_service.is_closed("2026-Güz")

    with pytest.raises(ValidationError, match="kapatılmıştır"):
        grade_service.add(sample.student.id, sample.course.id, "Ödev", 70)
    with pytest.raises(ValidationError, match="kapatılmıştır"):
        grade_service.update(grade.id, sample.student.id, sample.course.id, grade.exam_type, 10)
    with pytest.raises(ValidationError, match="kapatılmıştır"):
        grade_service.delete(grade.id)
    with pytest.raises(ValidationError, match="kapatılmıştır"):
        grade_service.save_sheet(sample.course.id, {sample.student.id: {"Proje": "50"}})
    # Notlar okunabilir ve raporlanabilir kalır.
    assert grade_service.get(grade.id).score == grade.score
    assert grade_service.student_report(sample.student.id).courses


def test_closed_semester_enforced_by_database_trigger(sample, db, semester_service):
    semester_service.close("2026-Güz")
    with pytest.raises(sqlite3.IntegrityError, match="DONEM_KAPALI"):
        db.execute(
            "INSERT INTO grades (student_id, course_id, exam_type, score, weight) "
            "VALUES (?, ?, 'Proje', 50, 30)",
            (sample.student.id, sample.course.id),
        )
    with pytest.raises(sqlite3.IntegrityError, match="DONEM_KAPALI"):
        db.run("UPDATE grades SET score = 1 WHERE course_id = ?", (sample.course.id,))


def test_other_semester_not_affected(sample, course_service, grade_service, semester_service):
    other = course_service.add("FIZ101", "Fizik I", 3, "", "2026-Bahar")
    semester_service.close("2026-Güz")
    grade = grade_service.add(sample.student.id, other.id, "Vize", 75)
    assert grade.score == 75


def test_reopen_allows_changes_again(sample, grade_service, semester_service):
    semester_service.close("2026-Güz")
    reopened = semester_service.reopen("2026-Güz")
    assert not reopened.closed and reopened.closed_at is None
    grade = grade_service.add(sample.student.id, sample.course.id, "Ödev", 70)
    assert grade.score == 70


def test_double_close_and_double_reopen_rejected(sample, semester_service):
    with pytest.raises(ValidationError, match="zaten açık"):
        semester_service.reopen("2026-Güz")
    semester_service.close("2026-Güz")
    with pytest.raises(ValidationError, match="zaten kapalı"):
        semester_service.close("2026-Güz")


def test_course_cannot_leave_or_enter_closed_semester(sample, course_service, semester_service):
    other = course_service.add("FIZ101", "Fizik I", 3, "", "2026-Bahar")
    semester_service.close("2026-Güz")
    course = sample.course
    with pytest.raises(ValidationError, match="taşınamaz"):
        course_service.update(course.id, course.code, course.name, course.credit,
                              course.instructor, "2026-Bahar")
    with pytest.raises(ValidationError, match="taşınamaz"):
        course_service.update(other.id, other.code, other.name, other.credit,
                              other.instructor, "2026-Güz")
    # Dönem değişmiyorsa diğer alanlar güncellenebilir.
    updated = course_service.update(course.id, course.code, "Programlama I", course.credit,
                                    course.instructor, course.semester)
    assert updated.name == "Programlama I"


def test_course_without_semester_never_locked(course_service, semester_service):
    course = course_service.add("GEN100", "Genel", 2)
    assert semester_service.closed_semester_of_course(course.id) is None
    assert not semester_service.is_closed("")


def test_closed_state_survives_reopen_of_database(tmp_path):
    path = tmp_path / "kalici.db"
    first = Database(path)
    CourseService(first).add("BIL101", "Programlama", 4, "", "2026-Güz")
    SemesterService(first).close("2026-Güz")
    first.close()
    second = Database(path)
    try:
        assert SemesterService(second).is_closed("2026-Güz")
    finally:
        second.close()


def test_v2_database_migrates_to_v3_with_existing_semesters(tmp_path):
    path = tmp_path / "eski.db"
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    for statement in MIGRATION_V2:
        conn.execute(statement)
    conn.execute("PRAGMA user_version = 2")
    conn.execute("INSERT INTO courses (code, name, semester) VALUES ('BIL101', 'P', '2025-Güz')")
    conn.commit()
    conn.close()
    db = Database(path)
    try:
        assert db.schema_version == SCHEMA_VERSION
        assert db.query_one("SELECT name, closed FROM semesters") == {
            "name": "2025-Güz", "closed": 0}
        assert (tmp_path / "eski.v2-yedek.db").is_file()
    finally:
        db.close()
