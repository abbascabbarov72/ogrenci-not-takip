"""Büyük veri kümesiyle performans ölçümü (#17).

Kullanım:  python tools/benchmark.py [öğrenci_sayısı]   (varsayılan 1000)

Geçici bir veritabanında N öğrenci, 20 ders, öğrenci başına 5 ders kaydı,
kayıt başına 4 not ve 14 haftalık yoklama üretir; rapor işlemlerinin
sürelerini ölçüp Markdown tablo olarak yazdırır.
"""

from __future__ import annotations

import platform
import random
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# pylint: disable=wrong-import-position
from app.config import EXAM_TYPES  # noqa: E402
from app.database import Database  # noqa: E402
from app.services import (  # noqa: E402
    AttendanceService,
    CourseService,
    GradeService,
    ReportService,
    StudentService,
)

COURSES = 20
COURSES_PER_STUDENT = 5


def build(db: Database, students: int) -> dict:
    rng = random.Random(42)  # nosec B311
    course_ids = [CourseService(db).add(f"DRS{i:03d}", f"Ders {i}", 3, "", "2026-Güz").id
                  for i in range(1, COURSES + 1)]
    with db.cursor() as cur:
        cur.executemany(
            "INSERT INTO students (student_no, first_name, last_name, department) "
            "VALUES (?, ?, ?, 'Bilgisayar')",
            [(f"{2026000000 + i}", f"Öğrenci{i}", "Şahinoğlu") for i in range(students)])
        student_ids = [r[0] for r in cur.execute("SELECT id FROM students").fetchall()]
        enrollments, grades, attendance = [], [], []
        for sid in student_ids:
            for cid in rng.sample(course_ids, COURSES_PER_STUDENT):
                enrollments.append((sid, cid))
                for exam in EXAM_TYPES:
                    grades.append((sid, cid, exam, rng.randint(20, 100), 25))
                for week in range(1, 15):
                    attendance.append((sid, cid, week, int(rng.random() > 0.1)))
        cur.executemany("INSERT INTO enrollments (student_id, course_id) VALUES (?, ?)",
                        enrollments)
        cur.executemany("INSERT INTO grades (student_id, course_id, exam_type, score, weight) "
                        "VALUES (?, ?, ?, ?, ?)", grades)
        cur.executemany("INSERT INTO attendance (student_id, course_id, week, present) "
                        "VALUES (?, ?, ?, ?)", attendance)
    return {"öğrenci": students, "ders": COURSES, "ders kaydı": len(enrollments),
            "not": len(grades), "yoklama satırı": len(attendance),
            "student_ids": student_ids, "course_ids": course_ids}


def timed(label, func, results):
    start = time.perf_counter()
    value = func()
    results.append((label, time.perf_counter() - start))
    return value


def run(students: int = 1000) -> tuple[dict, list]:
    with tempfile.TemporaryDirectory() as folder:
        db = Database(Path(folder) / "perf.db")
        results: list[tuple[str, float]] = []
        sizes = timed("Veri üretimi", lambda: build(db, students), results)
        grades = GradeService(db)
        reports = ReportService(StudentService(db), grades)
        attendance = AttendanceService(db)
        sid, cid = sizes["student_ids"][0], sizes["course_ids"][0]
        timed("Tek öğrenci karnesi (student_report)", lambda: grades.student_report(sid),
              results)
        timed("Ders çizelgesi (course_sheet)", lambda: grades.course_sheet(cid), results)
        timed("Ders devamsızlık özeti", lambda: attendance.course_summary(cid), results)
        timed("Sınıf özeti (class_summary)", grades.class_summary, results)
        out = Path(folder)
        timed("Sınıf raporu CSV", lambda: reports.class_csv(out / "s.csv"), results)
        timed("Sınıf raporu PDF", lambda: reports.class_pdf(out / "s.pdf"), results)
        timed("Sınıf raporu Excel", lambda: reports.class_xlsx(out / "s.xlsx"), results)
        timed("Öğrenci araması", lambda: StudentService(db).list("Öğrenci99"), results)
        db.close()
    return sizes, results


def main() -> None:
    students = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    sizes, results = run(students)
    print(f"Ortam: Python {platform.python_version()}, {platform.system()} "
          f"{platform.release()}, {platform.processor() or platform.machine()}")
    print("Veri: " + ", ".join(f"{k} {v}" for k, v in sizes.items()
                               if not k.endswith("_ids")))
    print("\n| İşlem | Süre (sn) |\n| --- | ---: |")
    for label, seconds in results:
        print(f"| {label} | {seconds:.3f} |")


if __name__ == "__main__":
    main()
