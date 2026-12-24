"""Sınır değer analizi ve negatif senaryolar (#13).

Teknikler: denklik sınıfı bölümleme (geçerli / geçersiz sınıflar) ve sınır
değer analizi (sınırın hemen altı, kendisi, hemen üstü).
"""

import sqlite3

import pytest

from app import database
from app.database import Database
from app.errors import NotFoundError, ValidationError
from app.grading import grade_point, letter_grade, weighted_average
from app.services import report_service as report_module
from app.services.auth_service import AuthService
from app.services.enrollment_service import EnrollmentService
from app.services.message_service import MessageService
from app.validators import (
    optional_text,
    parse_class_year,
    parse_decimal,
    validate_email,
    validate_password,
    validate_username,
)

PW = "Sifre2026"


# ------------------------------------------------------------ harf notu
@pytest.mark.parametrize("score, letter, point", [
    (100, "AA", 4.0), (90, "AA", 4.0), (89.99, "BA", 3.5), (85, "BA", 3.5),
    (84.99, "BB", 3.0), (80, "BB", 3.0), (79.99, "CB", 2.5), (75, "CB", 2.5),
    (74.99, "CC", 2.0), (70, "CC", 2.0), (69.99, "DC", 1.5), (65, "DC", 1.5),
    (64.99, "DD", 1.0), (60, "DD", 1.0), (59.99, "FD", 0.5), (50, "FD", 0.5),
    (49.99, "FF", 0.0), (49.5, "FF", 0.0), (0, "FF", 0.0),
])
def test_letter_scale_boundaries(score, letter, point):
    assert letter_grade(score) == letter
    assert grade_point(score) == point


def test_negative_score_falls_back_to_ff():
    assert letter_grade(-0.01) == "FF" and grade_point(-5) == 0.0


def test_no_rounding_up_to_next_letter():
    """Ortalama 2 basamağa yuvarlanır ama bir üst harfe tamamlanmaz:
    49.5 -> FF (50'ye yuvarlanmaz), 59.994 -> 59.99 -> FD."""
    assert weighted_average([(49.5, 1)]) == 49.5
    assert letter_grade(weighted_average([(49.5, 1)])) == "FF"
    assert weighted_average([(59.994, 1)]) == 59.99
    assert letter_grade(weighted_average([(59.994, 1)])) == "FD"
    # 2 basamakta 60.00'a yuvarlanan değer DD olur.
    assert weighted_average([(59.996, 1)]) == 60.0
    assert letter_grade(weighted_average([(59.996, 1)])) == "DD"


# ------------------------------------------------------- puan / ağırlık
@pytest.mark.parametrize("value", ["0", "100", "0,5", "99.99", " 50 "])
def test_score_valid_class(value):
    assert 0 <= parse_decimal(value, "Puan", 0, 100) <= 100


@pytest.mark.parametrize("value", ["-0.01", "100.01", "101", "abc", "", "nan", "inf",
                                   "1e3", "--5"])
def test_score_invalid_class(value):
    with pytest.raises(ValidationError):
        parse_decimal(value, "Puan", 0, 100)


@pytest.mark.parametrize("weight, ok", [("0", False), ("0.99", False), ("1", True),
                                        ("100", True), ("100.01", False), ("", True)])
def test_weight_boundaries(sample, grade_service, weight, ok):
    if ok:
        grade = grade_service.add(sample.student.id, sample.course.id, "Proje", 70, weight)
        assert 1 <= grade.weight <= 100
    else:
        with pytest.raises(ValidationError, match="Ağırlık"):
            grade_service.add(sample.student.id, sample.course.id, "Proje", 70, weight)


# ---------------------------------------------------------- metin alanları
def test_optional_text_length_boundary():
    assert optional_text("a" * 30, "Dönem", 30) == "a" * 30
    with pytest.raises(ValidationError, match="en fazla 30"):
        optional_text("a" * 31, "Dönem", 30)


def test_email_length_boundary():
    local = "a" * (120 - len("@okul.edu.tr"))
    assert validate_email(local + "@okul.edu.tr")
    with pytest.raises(ValidationError, match="120"):
        validate_email("b" + local + "@okul.edu.tr")


@pytest.mark.parametrize("value", ["0", "7", "x", "-1", "1.5"])
def test_class_year_invalid(value):
    with pytest.raises(ValidationError, match="Sınıf"):
        parse_class_year(value)


@pytest.mark.parametrize("value, expected", [("", None), ("1", 1), ("6", 6)])
def test_class_year_valid(value, expected):
    assert parse_class_year(value) == expected


@pytest.mark.parametrize("value, message", [("", "zorunludur"), ("ab", "3-32"),
                                            ("a" * 33, "3-32"), ("ali veli", "3-32"),
                                            ("ali;--", "3-32")])
def test_username_invalid(value, message):
    with pytest.raises(ValidationError, match=message):
        validate_username(value)


def test_username_length_boundaries():
    assert validate_username("abc") == "abc"
    assert validate_username("a" * 32) == "a" * 32


@pytest.mark.parametrize("value, message", [
    ("Abc1234", "en az 8"), ("abcdefgh", "harf ve bir rakam"), ("12345678", "harf ve bir"),
    (" Abc12345", "boşluk"), ("A1" + "x" * 127, "128"),
])
def test_password_policy_negative(value, message):
    with pytest.raises(ValidationError, match=message):
        validate_password(value)


def test_password_length_boundaries():
    assert validate_password("Abcdefg1") == "Abcdefg1"
    assert validate_password("A1" + "x" * 126) == "A1" + "x" * 126


# ------------------------------------------------------------- kimlik
@pytest.fixture()
def auth(db):
    return AuthService(db)


def test_auth_unknown_user(auth):
    with pytest.raises(NotFoundError):
        auth.get(999)
    with pytest.raises(NotFoundError):
        auth.change_password(999, PW, "Yeni2026x")


def test_demo_secret_still_required(auth):
    with pytest.raises(ValidationError, match="zorunludur"):
        auth.create_teacher("ogretmen", "Ad Soyad", "", enforce_policy=False)
    assert auth.create_teacher("ogretmen", "Ad Soyad", "1234", enforce_policy=False)


def test_student_password_negative_paths(sample, auth, student_service):
    with pytest.raises(ValidationError, match="aynı değil"):
        auth.set_student_password(sample.student.id, PW, "Baska2026")
    with pytest.raises(NotFoundError):
        auth.set_student_password(999, PW)
    auth.set_student_password(sample.student.id, PW, username="elif")
    other = student_service.add("2026002", "Ahmet", "Demir")
    with pytest.raises(ValidationError, match="başka bir hesapta"):
        auth.set_student_password(other.id, PW, username="ELIF")  # NOCASE


def test_change_password_paths(auth):
    teacher = auth.create_teacher("ogretmen", "Ad Soyad", PW)
    with pytest.raises(ValidationError, match="Mevcut şifre"):
        auth.change_password(teacher.id, "yanlis", "Yeni2026x")
    with pytest.raises(ValidationError, match="aynı değil"):
        auth.change_password(teacher.id, PW, "Yeni2026x", "Yeni2026y")
    auth.change_password(teacher.id, PW, "Yeni2026x", "Yeni2026x")
    assert auth.authenticate("ogretmen", "Yeni2026x").id == teacher.id


# ---------------------------------------------------------- ders kaydı
def test_enrollment_negative_paths(sample, db, student_service):
    enroll = EnrollmentService(db)
    with pytest.raises(NotFoundError, match="Öğrenci"):
        enroll.enroll(999, sample.course.id)
    with pytest.raises(NotFoundError, match="Ders"):
        enroll.enroll(sample.student.id, 999)
    assert enroll.enroll(sample.student.id, sample.course.id) is False  # mükerrer
    other = student_service.add("2026002", "Ahmet", "Demir")
    with pytest.raises(NotFoundError, match="kaydı bulunamadı"):
        enroll.unenroll(other.id, sample.course.id)


# --------------------------------------------------------- not / ders
def test_grade_update_to_existing_exam_type_rejected(sample, grade_service):
    final = next(g for g in grade_service.list_by_course(sample.course.id)
                 if g.exam_type == "Final")
    with pytest.raises(ValidationError, match="zaten girilmiş"):
        grade_service.update(final.id, sample.student.id, sample.course.id, "Vize", 50)


def test_grade_delete_unknown(grade_service):
    with pytest.raises(NotFoundError):
        grade_service.delete(999)


def test_course_sheet_class_year_filter(sample, student_service, grade_service):
    second = student_service.add("2026002", "Ahmet", "Demir", class_year=2)
    grade_service.add(second.id, sample.course.id, "Vize", 40)
    rows = grade_service.course_sheet(sample.course.id, class_year=2)
    assert [r.student.id for r in rows] == [second.id]


def test_save_sheet_rejects_unknown_exam_type(sample, grade_service):
    with pytest.raises(ValidationError, match="Geçersiz sınav türü"):
        grade_service.save_sheet(sample.course.id, {sample.student.id: {"Quiz": "50"}})


def test_course_update_to_duplicate_code(sample, course_service):
    other = sample.other_course
    with pytest.raises(ValidationError, match="zaten kayıtlı"):
        course_service.update(other.id, "BIL101", other.name, other.credit)


def test_departments_listed(sample, student_service):
    student_service.add("2026002", "Ahmet", "Demir", "Matematik")
    assert student_service.departments() == ["Bilgisayar Mühendisliği", "Matematik"]


# ------------------------------------------------------------- mesaj
def test_message_negative_paths(sample, db, auth):
    teacher = auth.create_teacher("ogretmen", "Ad Soyad", PW)
    student_user = auth.set_student_password(sample.student.id, PW)
    service = MessageService(db)
    with pytest.raises(ValidationError, match="Sınıf seçin"):
        service.send_to_class(teacher, None, "Konu", "Metin")
    message_id = service.send_to_course(teacher, sample.course.id, "Duyuru", "Yarın ders yok")
    with pytest.raises(ValidationError, match="Kendi gönderdiğiniz"):
        service.reply(teacher, message_id, "Tekrar")
    assert service.reply(student_user, message_id, "Teşekkürler")


def test_class_years_of_teacher(sample, db, auth, student_service):
    teacher = auth.create_teacher("ogretmen", "Ad Soyad", PW)
    student_service.update(sample.student.id, "2026001", "Elif", "Yılmaz", class_year=3)
    auth.set_student_password(sample.student.id, PW)
    assert MessageService(db).class_years_of_teacher(teacher.id) == [3]


@pytest.mark.parametrize("text, expected", [("kısa", "kısa"), ("a  b\n c", "a b c"),
                                            ("x" * 100, "x" * 79 + "…")])
def test_message_preview(text, expected):
    assert MessageService.preview(text) == expected


# ------------------------------------------------------------- rapor
def test_report_for_student_without_grades(student_service, report_service, tmp_path):
    student = student_service.add("2026005", "Notsuz", "Öğrenci")
    assert "Henüz not girilmemiş" in report_service.student_preview(student.id)
    assert report_service.student_pdf(student.id, tmp_path / "bos.pdf").stat().st_size > 0


def test_long_names_are_shortened():
    assert report_module._shorten("x" * 200, 20).endswith("...")  # pylint: disable=protected-access
    assert report_module._shorten("kısa", 200) == "kısa"  # pylint: disable=protected-access


def test_font_fallback_when_no_unicode_font(monkeypatch):
    monkeypatch.setattr(report_module, "_FONT_CANDIDATES", (("Yok", "/yok.ttf", "/yok-b.ttf"),))
    assert report_module._resolve_font() == ("Helvetica", None, None)  # pylint: disable=protected-access


# ---------------------------------------------------------- veritabanı
def test_failed_migration_rolls_back(tmp_path, monkeypatch):
    last_good = max(database.MIGRATIONS)
    broken = dict(database.MIGRATIONS)
    broken[99] = ("CREATE TABLE gecici (x INTEGER)", "BOZUK SQL")
    monkeypatch.setattr(database, "MIGRATIONS", broken)
    monkeypatch.setattr(database, "SCHEMA_VERSION", 99)
    with pytest.raises(sqlite3.OperationalError):
        Database(tmp_path / "bozuk.db")
    conn = sqlite3.connect(tmp_path / "bozuk.db")
    try:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == last_good
        names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master")}
        assert "gecici" not in names
    finally:
        conn.close()


def test_connection_property(db):
    assert isinstance(db.connection, sqlite3.Connection)
