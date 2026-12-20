"""Haftalık devamsızlık takibi ve devamsızlıktan kalma işaretlemesi.

Kural (app.config): dönem 14 hafta, en fazla MAX_ABSENT_WEEKS (4) hafta
devamsızlık yapılabilir. Sınırı aşan öğrenci o dersten otomatik olarak
"Devamsızlıktan Kaldı" (DZ) sayılır.
"""

from __future__ import annotations

from app.config import MAX_ABSENT_WEEKS, TERM_WEEKS
from app.database import Database
from app.errors import NotFoundError, ValidationError
from app.models import AttendanceRow, Student
from app.services.semester_service import SemesterService
from app.validators import clean


def parse_week(value) -> int:
    text = clean(value)
    if not text.isdigit() or not 1 <= int(text) <= TERM_WEEKS:
        raise ValidationError(f"Hafta 1 ile {TERM_WEEKS} arasında bir tam sayı olmalıdır.",
                              field="Hafta")
    return int(text)


def is_over_limit(absent_weeks: int) -> bool:
    return absent_weeks > MAX_ABSENT_WEEKS


class AttendanceService:
    def __init__(self, db: Database):
        self.db = db
        self.semesters = SemesterService(db)

    # ------------------------------------------------------------ yardımcı
    def _ensure_course(self, course_id) -> None:
        if self.db.query_one("SELECT id FROM courses WHERE id = ?", (course_id,)) is None:
            raise NotFoundError("Ders bulunamadı.")

    def _enrolled_ids(self, course_id) -> set[int]:
        rows = self.db.query("SELECT student_id FROM enrollments WHERE course_id = ?",
                             (course_id,))
        return {int(row["student_id"]) for row in rows}

    # -------------------------------------------------------------- kayıt
    def record(self, student_id, course_id, week, present: bool) -> None:
        """Tek öğrencinin bir haftalık devam bilgisini yazar (varsa günceller)."""
        self._ensure_course(course_id)
        week_no = parse_week(week)
        if int(student_id) not in self._enrolled_ids(course_id):
            raise ValidationError("Öğrenci bu derse kayıtlı değil.", field="Öğrenci")
        self.semesters.ensure_open(course_id)
        self.db.run(
            "INSERT INTO attendance (student_id, course_id, week, present) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(student_id, course_id, week) DO UPDATE SET present = excluded.present",
            (student_id, course_id, week_no, 1 if present else 0),
        )

    def record_week(self, course_id, week, absent_ids) -> int:
        """Bir haftanın yoklaması: listede olmayan kayıtlı öğrenciler 'geldi' sayılır.

        Kaydedilen öğrenci sayısını döndürür.
        """
        self._ensure_course(course_id)
        week_no = parse_week(week)
        self.semesters.ensure_open(course_id)
        enrolled = self._enrolled_ids(course_id)
        absent = {int(value) for value in absent_ids}
        unknown = absent - enrolled
        if unknown:
            raise ValidationError("Devamsız listesinde derse kayıtlı olmayan öğrenci var.",
                                  field="Öğrenci")
        rows = [(sid, course_id, week_no, 0 if sid in absent else 1) for sid in sorted(enrolled)]
        with self.db.cursor() as cur:
            cur.executemany(
                "INSERT INTO attendance (student_id, course_id, week, present) "
                "VALUES (?, ?, ?, ?) ON CONFLICT(student_id, course_id, week) "
                "DO UPDATE SET present = excluded.present",
                rows,
            )
        return len(rows)

    # -------------------------------------------------------------- sorgu
    def absent_weeks(self, student_id, course_id) -> int:
        row = self.db.query_one(
            "SELECT COUNT(*) AS total FROM attendance "
            "WHERE student_id = ? AND course_id = ? AND present = 0",
            (student_id, course_id),
        )
        return int(row["total"]) if row else 0

    def is_over_limit(self, student_id, course_id) -> bool:
        return is_over_limit(self.absent_weeks(student_id, course_id))

    def week_marks(self, course_id, week) -> dict[int, bool]:
        """Bir haftanın kayıtlı yoklaması: {öğrenci_id: geldi_mi}."""
        rows = self.db.query(
            "SELECT student_id, present FROM attendance WHERE course_id = ? AND week = ?",
            (course_id, parse_week(week)),
        )
        return {int(r["student_id"]): bool(r["present"]) for r in rows}

    def course_summary(self, course_id) -> list[AttendanceRow]:
        self._ensure_course(course_id)
        students = self.db.query(
            "SELECT s.* FROM enrollments e JOIN students s ON s.id = e.student_id "
            "WHERE e.course_id = ? ORDER BY s.student_no",
            (course_id,),
        )
        marks: dict[int, dict[int, bool]] = {}
        for row in self.db.query(
                "SELECT student_id, week, present FROM attendance WHERE course_id = ?",
                (course_id,)):
            marks.setdefault(int(row["student_id"]), {})[int(row["week"])] = bool(row["present"])
        result = []
        for row in students:
            weeks = marks.get(int(row["id"]), {})
            absent = sum(1 for present in weeks.values() if not present)
            result.append(AttendanceRow(
                student=Student.from_row(row),
                absent_weeks=absent,
                recorded_weeks=len(weeks),
                over_limit=is_over_limit(absent),
                weeks=weeks,
            ))
        return result

    def flagged(self, course_id) -> list[AttendanceRow]:
        """Devamsızlık sınırını aşan öğrenciler."""
        return [row for row in self.course_summary(course_id) if row.over_limit]

    def over_limit_courses(self, student_id) -> set[int]:
        """Öğrencinin devamsızlıktan kaldığı derslerin id'leri."""
        rows = self.db.query(
            "SELECT course_id FROM attendance WHERE student_id = ? AND present = 0 "
            "GROUP BY course_id HAVING COUNT(*) > ?",
            (student_id, MAX_ABSENT_WEEKS),
        )
        return {int(row["course_id"]) for row in rows}
