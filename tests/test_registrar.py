"""Öğrenci İşleri rolü: şema sürüm 5, bölüm tanımları, hesaplar ve rol seçimli giriş."""

import sqlite3

import pytest

from app import database
from app.database import SCHEMA, Database
from app.errors import AuthError, NotFoundError, ValidationError
from app.services.auth_service import AuthService
from app.services.department_service import DepartmentService

STRONG = "Guclu.Sifre123"  # nosec B105


@pytest.fixture()
def auth(db):
    return AuthService(db)


@pytest.fixture()
def departments(db):
    return DepartmentService(db)


# ------------------------------------------------------------ şema sürüm 5
def _make_v4_database(path):
    """Sürüm 4 uygulamanın oluşturduğu biçimde dolu bir veritabanı."""
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    for version in (2, 3, 4):
        for statement in database.MIGRATIONS[version]:
            conn.execute(statement)
    conn.execute("PRAGMA user_version = 4")
    conn.execute("INSERT INTO students (student_no, first_name, last_name, department) "
                 "VALUES ('2026001', 'Elif', 'Yılmaz', 'Bilgisayar Mühendisliği')")
    conn.execute("INSERT INTO students (student_no, first_name, last_name, department) "
                 "VALUES ('2026002', 'Ahmet', 'Demir', 'Bilgisayar Mühendisliği')")
    conn.execute("INSERT INTO students (student_no, first_name, last_name, department) "
                 "VALUES ('2026003', 'Zeynep', 'Kara', '')")
    conn.execute("INSERT INTO users (username, password_hash, role, full_name) "
                 "VALUES ('ogretmen1', 'x', 'teacher', 'Ayşe Kaya')")
    conn.execute("INSERT INTO users (username, password_hash, role, full_name, student_id) "
                 "VALUES ('ogrenci1', 'x', 'student', 'Elif Yılmaz', 1)")
    conn.execute("INSERT INTO courses (code, name, credit, teacher_id) "
                 "VALUES ('BIL101', 'Programlama', 4, 1)")
    conn.commit()
    conn.close()


def test_v4_to_v5_keeps_users_and_links(tmp_path):
    path = tmp_path / "notlar.db"
    _make_v4_database(path)
    db = Database(path)
    try:
        assert db.schema_version == 5
        users = db.query("SELECT username, role, student_id FROM users ORDER BY id")
        assert [(u["username"], u["role"], u["student_id"]) for u in users] == [
            ("ogretmen1", "teacher", None), ("ogrenci1", "student", 1)]
        assert db.query_one("SELECT teacher_id FROM courses")["teacher_id"] == 1
        assert not db.query("PRAGMA foreign_key_check")
        assert db.connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        # Öğrencilerdeki dolu bölüm adları tanımlı bölüm olur; boş olan olmaz.
        names = [d.name for d in DepartmentService(db).list()]
        assert names == ["Bilgisayar Mühendisliği"]
        assert DepartmentService(db).list()[0].student_count == 2
        # Yeni rol artık şemada kabul edilir.
        AuthService(db).create_registrar("isleri", "Deniz Aksoy", STRONG)
    finally:
        db.close()
    assert (tmp_path / "notlar.v4-yedek.db").is_file()


def test_v5_rejects_unknown_role(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.run("INSERT INTO users (username, password_hash, role, full_name) "
               "VALUES ('x', 'y', 'admin', 'Z')")


def test_migration_tolerates_existing_fk_problem(tmp_path):
    """Eski dosyada önceden bozuk kayıt varsa geçiş yine tamamlanır."""
    path = tmp_path / "eski.db"
    _make_v4_database(path)
    conn = sqlite3.connect(path)
    conn.execute("INSERT INTO grades (student_id, course_id, exam_type, score, weight) "
                 "VALUES (99, 1, 'Vize', 50, 40)")
    conn.commit()
    conn.close()
    db = Database(path)
    try:
        assert db.schema_version == 5
    finally:
        db.close()


def test_migration_step_that_breaks_links_is_rolled_back(tmp_path, monkeypatch):
    path = tmp_path / "bozuk.db"
    _make_v4_database(path)
    broken = dict(database.MIGRATIONS)
    broken[6] = ("DELETE FROM students WHERE id = 1",)
    monkeypatch.setattr(database, "MIGRATIONS", broken)
    monkeypatch.setattr(database, "SCHEMA_VERSION", 6)
    with pytest.raises(sqlite3.IntegrityError):
        Database(path)
    conn = sqlite3.connect(path)
    try:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 5
        assert conn.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 3
    finally:
        conn.close()


# ------------------------------------------------------------------ bölümler
def test_add_list_and_count(departments, student_service):
    departments.add("Elektrik Mühendisliği")
    student_service.add("2026001", "Elif", "Yılmaz", "Bilgisayar Mühendisliği")
    listed = departments.list()
    assert [d.name for d in listed] == ["Bilgisayar Mühendisliği", "Elektrik Mühendisliği"]
    assert [d.student_count for d in listed] == [1, 0]
    assert departments.count() == 2
    assert student_service.departments() == ["Bilgisayar Mühendisliği",
                                             "Elektrik Mühendisliği"]


def test_add_rejects_duplicate_and_bad_names(departments):
    departments.add("Fizik")
    with pytest.raises(ValidationError, match="zaten tanımlı"):
        departments.add("  fizik ")
    for bad in ("", " ", "A", "x" * 81):
        with pytest.raises(ValidationError):
            departments.add(bad)


def test_rename_updates_students(departments, student_service):
    student = student_service.add("2026001", "Elif", "Yılmaz", "Bilgisayar")
    department = departments.list()[0]
    renamed = departments.rename(department.id, "Bilgisayar Mühendisliği")
    assert renamed.name == "Bilgisayar Mühendisliği" and renamed.student_count == 1
    assert student_service.get(student.id).department == "Bilgisayar Mühendisliği"


def test_rename_to_existing_name_fails(departments):
    first = departments.add("Fizik")
    departments.add("Kimya")
    with pytest.raises(ValidationError, match="zaten tanımlı"):
        departments.rename(first.id, "Kimya")


def test_delete_only_when_empty(departments, student_service):
    used = departments.add("Bilgisayar")
    empty = departments.add("Fizik")
    student_service.add("2026001", "Elif", "Yılmaz", "Bilgisayar")
    with pytest.raises(ValidationError, match="1 öğrenci kayıtlı"):
        departments.delete(used.id)
    departments.delete(empty.id)
    assert [d.name for d in departments.list()] == ["Bilgisayar"]


def test_missing_department(departments):
    with pytest.raises(NotFoundError):
        departments.get(999)
    with pytest.raises(NotFoundError):
        departments.rename(999, "Fizik")
    with pytest.raises(NotFoundError):
        departments.delete(999)


def test_student_update_registers_new_department(departments, student_service):
    student = student_service.add("2026001", "Elif", "Yılmaz", "")
    assert departments.count() == 0
    student_service.update(student.id, "2026001", "Elif", "Yılmaz", "Matematik")
    assert [d.name for d in departments.list()] == ["Matematik"]


# ------------------------------------------------------------------ hesaplar
def test_create_registrar_and_login_with_role(auth):
    user = auth.create_registrar("isleri", "Deniz Aksoy", STRONG)
    assert user.is_registrar and not user.is_teacher and not user.is_student
    assert user.role_label == "Öğrenci İşleri"
    assert [u.username for u in auth.registrars()] == ["isleri"]
    assert auth.authenticate("isleri", STRONG, role="registrar").id == user.id
    assert auth.authenticate("isleri", STRONG).id == user.id


def test_wrong_role_is_reported_only_after_password(auth):
    auth.create_teacher("ogretmen1", "Ayşe Kaya", STRONG)
    with pytest.raises(AuthError, match="Öğretmen hesabı"):
        auth.authenticate("ogretmen1", STRONG, role="registrar")
    with pytest.raises(AuthError) as wrong:
        auth.authenticate("ogretmen1", "yanlis", role="registrar")
    assert "Öğretmen" not in str(wrong.value)


def test_registrar_does_not_take_unowned_courses(auth, course_service):
    course = course_service.add("BIL101", "Programlama", 4, "Dr. Kaya", "2026-Güz")
    auth.create_registrar("isleri", "Deniz Aksoy", STRONG)
    assert course_service.get(course.id).teacher_id is None
    teacher = auth.create_teacher("ogretmen1", "Ayşe Kaya", STRONG)
    assert course_service.get(course.id).teacher_id == teacher.id


def test_registrar_username_must_be_unique(auth):
    auth.create_teacher("ogretmen1", "Ayşe Kaya", STRONG)
    with pytest.raises(ValidationError):
        auth.create_registrar("OGRETMEN1", "Deniz Aksoy", STRONG)
