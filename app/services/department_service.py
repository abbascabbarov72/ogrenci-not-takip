"""Bölüm tanımları (Öğrenci İşleri).

Öğrenci kaydı bölümü metin olarak tutar; bu servis tanımlı bölüm listesini yönetir.
Bölüm adı değiştirildiğinde o bölümdeki öğrencilerin kaydı da aynı işlemde
güncellenir. Öğrencisi olan bölüm silinemez.
"""

from __future__ import annotations

import sqlite3

from app.database import Database
from app.errors import NotFoundError, ValidationError
from app.models import Department
from app.validators import require_text

DUPLICATE = "Bu bölüm zaten tanımlı."
_SELECT = """SELECT d.id, d.name,
                    (SELECT COUNT(*) FROM students s WHERE s.department = d.name)
                        AS student_count
             FROM departments d"""


class DepartmentService:
    def __init__(self, db: Database):
        self.db = db

    @staticmethod
    def _name(name) -> str:
        return require_text(name, "Bölüm adı", max_length=80, min_length=2)

    def list(self) -> list[Department]:
        rows = self.db.query(f"{_SELECT} ORDER BY d.name")
        return [Department.from_row(row) for row in rows]

    def get(self, department_id) -> Department:
        row = self.db.query_one(f"{_SELECT} WHERE d.id = ?",
                                (department_id,))
        if row is None:
            raise NotFoundError("Bölüm bulunamadı.")
        return Department.from_row(row)

    def add(self, name) -> Department:
        value = self._name(name)
        try:
            new_id = self.db.execute("INSERT INTO departments (name) VALUES (?)", (value,))
        except sqlite3.IntegrityError as exc:
            raise ValidationError(DUPLICATE, field="Bölüm adı") from exc
        return self.get(new_id)

    def rename(self, department_id, name) -> Department:
        old = self.get(department_id)
        value = self._name(name)
        try:
            with self.db.cursor() as cur:
                cur.execute("UPDATE departments SET name = ? WHERE id = ?",
                            (value, department_id))
                cur.execute("UPDATE students SET department = ? WHERE department = ?",
                            (value, old.name))
        except sqlite3.IntegrityError as exc:
            raise ValidationError(DUPLICATE, field="Bölüm adı") from exc
        return self.get(department_id)

    def delete(self, department_id) -> None:
        department = self.get(department_id)
        if department.student_count:
            raise ValidationError(
                f"{department.name} bölümünde {department.student_count} öğrenci kayıtlı. "
                "Önce öğrencilerin bölümünü değiştirin."
            )
        self.db.run("DELETE FROM departments WHERE id = ?", (department_id,))

    def count(self) -> int:
        row = self.db.query_one("SELECT COUNT(*) AS total FROM departments")
        return int(row["total"]) if row else 0
