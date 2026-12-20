"""Dönem bazlı listeleme ve dönem sonu kapanışı.

Kapatılan dönemin derslerinde not eklenemez, güncellenemez ve silinemez.
Kapanış geri alınabilir (ör. not itirazı sonrası düzeltme için).
"""

from __future__ import annotations

from app.database import Database
from app.errors import NotFoundError, ValidationError
from app.models import Semester
from app.validators import clean

LIST_SQL = """
    SELECT names.name AS name,
           COALESCE(s.closed, 0) AS closed,
           s.closed_at AS closed_at,
           (SELECT COUNT(*) FROM courses c WHERE c.semester = names.name) AS course_count
    FROM (SELECT semester AS name FROM courses WHERE semester <> ''
          UNION SELECT name FROM semesters) AS names
    LEFT JOIN semesters s ON s.name = names.name
    ORDER BY names.name
"""


class SemesterService:
    def __init__(self, db: Database):
        self.db = db

    # ---------------------------------------------------------------- sorgu
    def list(self) -> list[Semester]:
        return [Semester.from_row(row) for row in self.db.query(LIST_SQL)]

    def get(self, name) -> Semester:
        key = clean(name)
        for semester in self.list():
            if semester.name == key:
                return semester
        raise NotFoundError(f"'{key}' dönemi bulunamadı.")

    def is_closed(self, name) -> bool:
        key = clean(name)
        if not key:
            return False
        row = self.db.query_one("SELECT closed FROM semesters WHERE name = ?", (key,))
        return bool(row and row["closed"])

    def closed_semester_of_course(self, course_id) -> str | None:
        """Ders kapalı bir döneme aitse dönemin adını döndürür."""
        row = self.db.query_one(
            "SELECT s.name FROM courses c JOIN semesters s ON s.name = c.semester "
            "WHERE c.id = ? AND s.closed = 1",
            (course_id,),
        )
        return row["name"] if row else None

    def ensure_open(self, course_id) -> None:
        name = self.closed_semester_of_course(course_id)
        if name:
            raise ValidationError(
                f"{name} dönemi kapatılmıştır; bu dersin notları değiştirilemez.",
                field="Dönem",
            )

    # -------------------------------------------------------------- kapanış
    def close(self, name) -> Semester:
        semester = self.get(name)
        if semester.closed:
            raise ValidationError(f"{semester.name} dönemi zaten kapalı.", field="Dönem")
        self.db.run(
            "INSERT INTO semesters (name, closed, closed_at) "
            "VALUES (?, 1, datetime('now', 'localtime')) "
            "ON CONFLICT(name) DO UPDATE SET closed = 1, closed_at = excluded.closed_at",
            (semester.name,),
        )
        return self.get(semester.name)

    def reopen(self, name) -> Semester:
        semester = self.get(name)
        if not semester.closed:
            raise ValidationError(f"{semester.name} dönemi zaten açık.", field="Dönem")
        self.db.run("UPDATE semesters SET closed = 0, closed_at = NULL WHERE name = ?",
                    (semester.name,))
        return self.get(semester.name)
