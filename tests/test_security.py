"""Güvenlik kontrol listesi testleri (#17). Ayrıntı: docs/guvenlik_performans_uat.md"""

import csv
import re
import sqlite3
import time

import pytest

from app import config
from app.errors import AuthError, NotFoundError
from app.services.auth_service import (
    ITERATIONS,
    AuthService,
    hash_password,
    verify_password,
)
from app.services.enrollment_service import EnrollmentService
from app.services.message_service import MessageService

PW = "Sifre2026"
INJECTIONS = (
    "' OR '1'='1",
    "'; DROP TABLE students; --",
    "\" OR 1=1 --",
    "%' UNION SELECT username, password_hash, 1, 1, 1, 1, 1, 1 FROM users --",
)


# GK-01 SQL enjeksiyonu: tüm sorgular parametreli
@pytest.mark.parametrize("payload", INJECTIONS)
def test_sql_injection_in_search_is_inert(sample, db, student_service, course_service, payload):
    assert student_service.list(payload) == []
    assert course_service.list(payload) == []
    tables = {r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"students", "users", "grades"} <= tables
    assert student_service.count() == 1


@pytest.mark.parametrize("payload", INJECTIONS)
def test_sql_injection_in_login_is_rejected(db, payload):
    auth = AuthService(db)
    auth.create_teacher("ogretmen", "Ad Soyad", PW)
    with pytest.raises(AuthError):
        auth.authenticate(payload, payload)
    with pytest.raises(AuthError):
        auth.authenticate("ogretmen", payload)


def test_injection_text_is_stored_literally(student_service):
    student = student_service.add("2026900", "Robert'); DROP TABLE students;--", "Tables")
    assert student_service.get(student.id).first_name.startswith("Robert');")


# GK-02 Parola saklama
def test_passwords_are_salted_pbkdf2_hashes(db):
    auth = AuthService(db)
    first = auth.create_teacher("ogretmen1", "Bir", PW)
    second = auth.create_teacher("ogretmen2", "Iki", PW)
    rows = db.query("SELECT password_hash FROM users ORDER BY id")
    hashes = [r["password_hash"] for r in rows]
    assert all(PW not in h for h in hashes)
    assert hashes[0] != hashes[1]  # aynı parola, farklı tuz
    assert all(re.fullmatch(r"pbkdf2_sha256\$\d+\$[0-9a-f]{32}\$[0-9a-f]{64}", h)
               for h in hashes)
    assert ITERATIONS >= 200_000
    assert first.id != second.id


@pytest.mark.parametrize("stored", ["", "duz-metin", "md5$1$aa$bb", "pbkdf2_sha256$x$zz$yy",
                                    "pbkdf2_sha256$1$00"])
def test_malformed_hashes_never_verify(stored):
    assert verify_password(PW, stored) is False


def test_hash_roundtrip_and_wrong_password():
    stored = hash_password(PW)
    assert verify_password(PW, stored)
    assert not verify_password(PW.lower(), stored)


# GK-03 Kullanıcı adı tahmini: bilinmeyen kullanıcı ile hatalı parola aynı mesaj
def test_same_error_for_unknown_user_and_wrong_password(db):
    auth = AuthService(db)
    auth.create_teacher("ogretmen", "Ad Soyad", PW)
    with pytest.raises(AuthError) as unknown:
        auth.authenticate("yok", PW)
    with pytest.raises(AuthError) as wrong:
        auth.authenticate("ogretmen", "Yanlis2026")
    assert str(unknown.value) == str(wrong.value)


def test_unknown_user_takes_comparable_time(db):
    """Bilinmeyen kullanıcıda da PBKDF2 çalışır (sahte özet ile)."""
    auth = AuthService(db)
    auth.create_teacher("ogretmen", "Ad Soyad", PW)

    def measure(username):
        start = time.perf_counter()
        with pytest.raises(AuthError):
            auth.authenticate(username, "Yanlis2026")
        return time.perf_counter() - start

    known = min(measure("ogretmen") for _ in range(3))
    unknown = min(measure("kimse") for _ in range(3))
    assert unknown > known * 0.3  # aynı büyüklük mertebesi


# GK-04 Yetkilendirme: öğrenci başkasına gelen mesajı okuyamaz
def test_student_cannot_read_other_students_messages(db, student_service, course_service):
    auth = AuthService(db)
    teacher = auth.create_teacher("ogretmen", "Ad Soyad", PW)
    course = course_service.add("BIL101", "Programlama", 4, teacher_id=teacher.id)
    first = student_service.add("2026001", "Elif", "Yılmaz")
    second = student_service.add("2026002", "Ahmet", "Demir")
    EnrollmentService(db).enroll(first.id, course.id)
    user1 = auth.set_student_password(first.id, PW)
    user2 = auth.set_student_password(second.id, PW)
    service = MessageService(db)
    message_id = service.send_to_student(teacher, first.id, "Not", "Özel bilgi")
    assert service.get(user1, message_id).subject == "Not"
    with pytest.raises(NotFoundError):
        service.get(user2, message_id)
    assert service.inbox(user2) == []


# GK-05 CSV / Excel formül enjeksiyonu
@pytest.mark.parametrize("name", ["=1+1", "+SUM(A1)", "-2+3", "@cmd"])
def test_csv_formula_injection_neutralised(student_service, report_service, tmp_path, name):
    student = student_service.add("2026901", name, "Test")
    path = report_service.student_csv(student.id, tmp_path / "k.csv")
    with path.open(encoding=config.CSV_ENCODING, newline="") as handle:
        rows = list(csv.reader(handle, delimiter=config.CSV_DELIMITER))
    assert rows[1][1].startswith("'")


# GK-06 Bütünlük: veritabanı kısıtları servis katmanı atlansa bile çalışır
@pytest.mark.parametrize("sql", [
    "INSERT INTO grades (student_id, course_id, exam_type, score) VALUES (1, 1, 'Ödev', 101)",
    "INSERT INTO grades (student_id, course_id, exam_type, score) VALUES (999, 1, 'Ödev', 50)",
    "INSERT INTO courses (code, name, credit) VALUES ('X1', 'X', 11)",
    "INSERT INTO attendance (student_id, course_id, week, present) VALUES (1, 1, 15, 1)",
])
def test_database_constraints_block_bad_rows(sample, db, sql):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(sql)
