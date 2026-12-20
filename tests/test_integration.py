"""Servisler arası uçtan uca senaryolar (#15).

Arayüz kullanılmadan, kullanıcının yaptığı işlemler servis katmanı üzerinden
sırasıyla yürütülür: giriş -> ders/öğrenci -> kayıt -> not -> devamsızlık ->
rapor üretimi -> dönem kapanışı -> veritabanının yeniden açılması.
"""

import csv
import sqlite3

import pytest
from openpyxl import load_workbook

import main
from app import config
from app.database import SCHEMA, Database
from app.errors import AuthError, ValidationError
from app.services import (
    AttendanceService,
    AuthService,
    CourseService,
    EnrollmentService,
    GradeService,
    MessageService,
    ReportService,
    SemesterService,
    StudentService,
)

PW = "Sifre2026"
TURKISH_DIR = "Öğrenci Çıktıları ğüşıöç İŞ"


class Services:  # pylint: disable=too-few-public-methods,too-many-instance-attributes
    def __init__(self, db):
        self.db = db
        self.auth = AuthService(db)
        self.students = StudentService(db)
        self.courses = CourseService(db)
        self.enroll = EnrollmentService(db)
        self.grades = GradeService(db)
        self.reports = ReportService(self.students, self.grades)
        self.attendance = AttendanceService(db)
        self.semesters = SemesterService(db)
        self.messages = MessageService(db)


@pytest.fixture()
def turkish_path(tmp_path):
    folder = tmp_path / TURKISH_DIR
    folder.mkdir()
    return folder


def test_login_grade_entry_and_reports_end_to_end(turkish_path):
    db_path = turkish_path / "notlar şçğ.db"
    app = Services(Database(db_path))
    try:
        # 1) İlk öğretmen hesabı ve giriş
        teacher = app.auth.create_teacher("ayse.kaya", "Ayşe Kaya", PW, PW)
        with pytest.raises(AuthError):
            app.auth.authenticate("ayse.kaya", "yanlis")
        assert app.auth.authenticate("AYSE.KAYA", PW).id == teacher.id  # büyük/küçük harf

        # 2) Ders ve öğrenciler, öğrenci portal hesabı
        course = app.courses.add("BIL101", "Programlama", 4, "", "2026-Güz", teacher.id)
        elif_ = app.students.add("2026001", "Elif", "Yılmaz", "Bilgisayar", class_year=1)
        ahmet = app.students.add("2026002", "Ahmet", "Şahin", "Bilgisayar", class_year=1)
        for student in (elif_, ahmet):
            app.enroll.enroll(student.id, course.id)
        student_user = app.auth.set_student_password(elif_.id, PW)

        # 3) Toplu not girişi ve tek not düzeltme
        added, updated = app.grades.save_sheet(course.id, {
            elif_.id: {"Vize": "80", "Final": "60"},
            ahmet.id: {"Vize": "40", "Final": "45,5"},
        })
        assert (added, updated) == (4, 0)
        sheet = {row.student.id: row for row in app.grades.course_sheet(course.id)}
        assert sheet[elif_.id].average == 68.0 and sheet[elif_.id].letter == "DC"
        assert sheet[ahmet.id].status == "Kaldı"

        # 4) Devamsızlık: Ahmet 5 hafta gelmedi -> DZ
        for week in range(1, 6):
            app.attendance.record_week(course.id, week, absent_ids=[ahmet.id])
        assert [r.student.id for r in app.attendance.flagged(course.id)] == [ahmet.id]

        # 5) Öğretmen duyurusu öğrenciye ulaşır
        app.messages.send_to_course(teacher, course.id, "Final", "Final notları girildi.")
        assert app.messages.unread_count(student_user) == 1

        # 6) Raporlar Türkçe karakterli klasöre yazılır
        out = turkish_path / "raporlar"
        pdf = app.reports.student_pdf(elif_.id, out / "karne_Elif_Yılmaz.pdf")
        class_csv = app.reports.class_csv(out / "sınıf_raporu.csv")
        class_xlsx = app.reports.class_xlsx(out / "sınıf_raporu.xlsx")
        attendance_xlsx = app.reports.attendance_xlsx(course.id, out / "devamsızlık.xlsx")
        assert pdf.read_bytes().startswith(b"%PDF")
        with class_csv.open(encoding=config.CSV_ENCODING, newline="") as handle:
            rows = list(csv.reader(handle, delimiter=config.CSV_DELIMITER))
        assert rows[1][:2] == ["2026001", "Elif Yılmaz"]
        assert rows[2][1] == "Ahmet Şahin" and rows[2][-1] == "Kaldı"
        sheet_rows = list(load_workbook(class_xlsx)["Ders Sonuçları"].iter_rows(values_only=True))
        assert ("2026002", "Ahmet Şahin", "BIL101", "Programlama", 4, 43.3, "DZ",
                "Devamsızlıktan Kaldı") in sheet_rows
        assert attendance_xlsx.is_file()

        # 7) Dönem kapanışı: notlar kilitlenir, raporlar çalışmaya devam eder
        app.semesters.close("2026-Güz")
        with pytest.raises(ValidationError):
            app.grades.save_sheet(course.id, {elif_.id: {"Ödev": "90"}})
        assert app.reports.student_preview(elif_.id)
    finally:
        app.db.close()

    # 8) Uygulama yeniden açıldığında her şey yerinde
    reopened = Services(Database(db_path))
    try:
        assert reopened.semesters.is_closed("2026-Güz")
        report = reopened.grades.student_report(elif_.id)
        assert report.gpa == 1.5 and report.status == "Geçti"
        assert reopened.auth.authenticate("2026001", PW).is_student
    finally:
        reopened.db.close()


def test_main_cli_with_turkish_db_path(turkish_path):
    """main.py, Türkçe karakter içeren yolda demo veritabanını kurup açabilmelidir."""
    path = turkish_path / "demo ışık.db"
    args = main.build_parser().parse_args(["--demo", "--db", str(path)])
    db = main.prepare_database(args)
    try:
        assert path.is_file()
        assert StudentService(db).count() == 30
        assert db.schema_version >= 4
    finally:
        db.close()


def test_backup_and_migration_in_turkish_folder(turkish_path):
    """Eski şemalı dosya Türkçe klasörde yedeklenip güncellenir."""
    path = turkish_path / "eski_notlar.db"
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    conn.execute("INSERT INTO students (student_no, first_name, last_name) "
                 "VALUES ('1', 'Çağla', 'Öztürk')")
    conn.commit()
    conn.close()
    db = Database(path)
    try:
        assert db.backup_path == turkish_path / "eski_notlar.v1-yedek.db"
        assert db.backup_path.is_file()
        assert db.query_one("SELECT first_name FROM students")["first_name"] == "Çağla"
    finally:
        db.close()
