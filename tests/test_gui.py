"""Tkinter arayüzü için otomatik GUI testleri (#11).

Ekran sunucusu olmayan ortamlarda (ör. DISPLAY tanımsız Linux) tüm modül
otomatik olarak atlanır. CI'da Linux üzerinde ``xvfb-run`` ile sanal ekran
sağlanır; Windows çalıştırıcılarında gerçek masaüstü oturumu kullanılır.
"""

import shutil
from unittest import mock

import pytest

import main
from app.database import Database
from app.services.auth_service import AuthService


def _tk_available() -> bool:
    try:
        import tkinter  # pylint: disable=import-outside-toplevel

        root = tkinter.Tk()
        root.destroy()
        return True
    except Exception:  # pylint: disable=broad-except  # noqa: BLE001
        return False


pytestmark = [pytest.mark.gui,
              pytest.mark.skipif(not _tk_available(), reason="Ekran (Tk) yok")]

PW = "Sifre2026"


@pytest.fixture(scope="module")
def demo_template(tmp_path_factory):
    path = tmp_path_factory.mktemp("gui") / "demo.db"
    main.prepare_database(main.build_parser().parse_args(["--demo", "--db", str(path)])).close()
    return path


def _open(db, path):
    from app.ui.app_window import AppWindow  # pylint: disable=import-outside-toplevel

    window = AppWindow(db, db_path=str(path))
    window.withdraw()
    window.update_idletasks()
    return window


@pytest.fixture()
def window(tmp_path, demo_template):
    """Demo veritabanının taze kopyasıyla açılmış, giriş ekranındaki pencere."""
    path = tmp_path / "demo.db"
    shutil.copy(demo_template, path)
    win = _open(Database(path), path)
    yield win
    if win.winfo_exists():
        win._on_close()  # pylint: disable=protected-access


def _role_for(username: str) -> str:
    if username.startswith("ogrenciisleri"):
        return "registrar"
    return "student" if username.startswith("ogrenci") else "teacher"


def _login(win, username, password="1234", role=None):
    view = win.login_view
    view.set_role(role or _role_for(username))
    view.username.set(username)
    view.password.set(password)
    view.submit()
    win.update_idletasks()


# ------------------------------------------------------------ giriş ekranı
def test_first_run_shows_setup_and_creates_teacher(tmp_path):
    path = tmp_path / "bos.db"
    win = _open(Database(path), path)
    try:
        assert win.current_user is None
        assert win.setup_view.winfo_manager() == "pack"
        setup = win.setup_view
        for key, value in (("full_name", "Ayşe Kaya"), ("username", "ayse"),
                           ("password", "zayif"), ("again", "zayif")):
            setup.vars[key].set(value)
        setup.submit()
        assert win.current_user is None  # zayıf parola reddedildi, form hatası gösterildi
        for key in ("password", "again"):
            setup.vars[key].set(PW)
        setup.submit()
        assert win.current_user is not None and win.current_user.is_teacher
        assert win.teacher_view.winfo_manager() == "pack"
    finally:
        win._on_close()  # pylint: disable=protected-access


def test_wrong_password_stays_on_login(window):
    assert window.login_view.winfo_manager() == "pack"
    _login(window, "ogretmen1", "yanlis")
    assert window.current_user is None
    assert window.login_view.password.get() == "yanlis"  # alan temizlenmez, hata gösterilir


# ---------------------------------------------------------- öğretmen paneli
def test_teacher_login_and_every_page_opens(window):
    from app.ui.app_window import TEACHER_PAGES  # pylint: disable=import-outside-toplevel

    _login(window, "ogretmen1")
    assert window.current_user.username == "ogretmen1"
    assert "Öğretmen Paneli" in window.title()
    for key, label in TEACHER_PAGES:
        window.show_page(key)
        window.update_idletasks()
        assert str(window.notebook.select()) == str(window.teacher_pages[key])
        assert label in window.status_var.get()
    window.logout()
    assert window.current_user is None and window.login_view.winfo_manager() == "pack"


def test_students_form_add_validation_and_search(window):
    _login(window, "ogrenciisleri")
    window.show_page("students")
    tab = window.students_tab
    tab.vars["student_no"].set("")
    tab.vars["first_name"].set("Deneme")
    tab._on_add()  # pylint: disable=protected-access
    assert window.student_service.list("Deneme") == []  # zorunlu alan eksik
    tab.vars["student_no"].set("2099001")
    tab.vars["last_name"].set("Öğrenci")
    tab._on_add()  # pylint: disable=protected-access
    added = window.student_service.list("2099001")
    assert [s.full_name for s in added] == ["Deneme Öğrenci"]
    tab.search_var.set("2099001")
    window.update_idletasks()
    assert len(tab.tree.get_children()) == 1


def test_courses_form_adds_course(window):
    _login(window, "ogrenciisleri")
    window.show_page("courses")
    tab = window.courses_tab
    for key, value in (("code", "QA401"), ("name", "Yazılım Kalitesi"), ("credit", "3"),
                       ("semester", "2026-Güz")):
        tab.vars[key].set(value)
    tab._on_add()  # pylint: disable=protected-access
    assert any(c.code == "QA401" for c in window.course_service.list("QA401"))


def test_grade_entry_flow_through_steps(window):
    _login(window, "ogretmen1")
    window.show_page("grades")
    flow = window.grades_tab
    picker = flow.pages["courses"]
    picker.tree.selection_set(picker.tree.get_children()[0])
    picker.open()
    assert flow.step == "students" and flow.course is not None
    students = flow.pages["students"]
    first = students.tree.get_children()[0]
    students.tree.selection_set(first)
    students.edit()
    assert flow.step == "student"
    editor = flow.pages["student"]
    editor.exam_var.set("Proje")
    editor._load_exam()  # pylint: disable=protected-access
    editor.score_var.set("150")
    editor.save()
    assert "0 ile 100" in editor.form.fields["score"].error.cget("text")
    editor.score_var.set("77")
    editor.weight_var.set("30")
    editor.save()
    grades = window.grade_service.list_by_student(flow.student.id)
    assert any(g.exam_type == "Proje" and g.score == 77 and g.course_id == flow.course.id
               for g in grades)
    flow.back()
    flow.back()
    assert flow.step == "courses"


def test_semester_close_button_locks_grades(window):
    _login(window, "ogretmen1")
    window.show_page("grades")
    picker = window.grades_tab.pages["courses"]
    semester = list(picker.semester_combo["values"])[1]
    picker.semester_var.set(semester)
    picker._filter_changed()  # pylint: disable=protected-access
    assert picker.lock_button.winfo_manager() == "grid"
    with mock.patch("app.ui.grades_tab.messagebox.askyesno", return_value=True):
        picker.toggle_semester()
    assert window.semester_service.is_closed(semester)
    assert picker.lock_button.cget("text") == "Dönemi Yeniden Aç"
    with mock.patch("app.ui.grades_tab.messagebox.askyesno", return_value=True):
        picker.toggle_semester()
    assert not window.semester_service.is_closed(semester)


def test_attendance_tab_toggle_and_save(window):
    _login(window, "ogretmen1")
    window.show_page("attendance")
    tab = window.attendance_tab
    course = tab.selected_course()
    assert course is not None and tab.tree.get_children()
    tab.week_var.set("12")
    tab.load()
    first = tab.tree.get_children()[0]
    tab.tree.selection_set(first)
    tab.toggle()
    assert tab.tree.item(first, "values")[2] == "Gelmedi"
    tab.save()
    marks = window.attendance_service.week_marks(course.id, 12)
    assert marks[int(first)] is False and list(marks.values()).count(False) == 1


def test_reports_export_all_formats(window, tmp_path):
    _login(window, "ogretmen1")
    window.show_page("reports")
    tab = window.reports_tab
    for extension in ("pdf", "csv", "xlsx"):
        target = tmp_path / f"sinif.{extension}"
        with mock.patch("app.ui.reports_tab.filedialog.asksaveasfilename",
                        return_value=str(target)), \
                mock.patch("app.ui.reports_tab.messagebox.showinfo"):
            tab._export_class(extension)  # pylint: disable=protected-access
        assert target.is_file() and target.stat().st_size > 0


# ---------------------------------------------------------- öğrenci portalı
def test_student_portal_shows_only_own_data(window):
    from app.ui.student_portal import MENU  # pylint: disable=import-outside-toplevel

    _login(window, "ogrenci1")
    user = window.current_user
    assert user.is_student and "Öğrenci Portalı" in window.title()
    portal = window.student_view
    assert portal.current_student_id == user.student_id
    for key, _label in MENU:
        portal.show(key)
        window.update_idletasks()
    window.logout()
    assert portal.current_student_id is None


def test_student_cannot_open_teacher_pages(window):
    _login(window, "ogrenci1")
    before = str(window.notebook.select())
    window.show_page("grades")  # öğrenci için yok sayılır
    assert str(window.notebook.select()) == before
    assert window.teacher_view.winfo_manager() == ""


def test_real_database_requires_strong_password_accounts(tmp_path):
    path = tmp_path / "gercek.db"
    db = Database(path)
    AuthService(db).create_teacher("hoca", "Gerçek Hoca", PW)
    win = _open(db, path)
    try:
        assert win.login_view.demo_panel is None
        _login(win, "hoca", PW)
        assert win.current_user.username == "hoca"
    finally:
        win._on_close()  # pylint: disable=protected-access


# ------------------------------------------------------------ Öğrenci İşleri
def test_registrar_panel_pages_and_limits(window):
    from app.ui.app_window import REGISTRAR_PAGES  # pylint: disable=import-outside-toplevel

    _login(window, "ogrenciisleri")
    assert window.current_user.is_registrar
    assert "Öğrenci İşleri Paneli" in window.title()
    keys = {str(button): key for key, button in window.teacher_nav_buttons.items()}
    parent = window.teacher_nav_buttons["students"].master
    visible = [keys[str(w)] for w in parent.pack_slaves() if str(w) in keys]
    assert visible == [key for key, _ in REGISTRAR_PAGES]
    for key, label in REGISTRAR_PAGES:
        window.show_page(key)
        window.update_idletasks()
        assert str(window.notebook.select()) == str(window.teacher_pages[key])
        assert label in window.status_var.get()
    before = str(window.notebook.select())
    window.show_page("grades")  # not girişi Öğrenci İşleri'nde yok
    assert str(window.notebook.select()) == before
    window.logout()
    _login(window, "ogretmen1")
    assert window.teacher_nav_buttons["departments"].winfo_manager() == ""
    assert window.teacher_nav_buttons["grades"].winfo_manager() == "pack"


def test_registrar_manages_departments(window):
    _login(window, "ogrenciisleri")
    window.show_page("departments")
    tab = window.departments_tab
    start = len(tab.tree.get_children())
    tab.name_var.set("Endüstri Mühendisliği")
    tab._on_add()  # pylint: disable=protected-access
    assert len(tab.tree.get_children()) == start + 1
    new_id = next(i for i in tab.tree.get_children()
                  if tab.tree.item(i, "values")[0] == "Endüstri Mühendisliği")
    tab.tree.selection_set(new_id)
    tab._on_select()  # pylint: disable=protected-access
    tab.name_var.set("Endüstri Müh.")
    tab._on_update()  # pylint: disable=protected-access
    assert window.department_service.get(int(new_id)).name == "Endüstri Müh."
    count = len(tab.tree.get_children())
    tab._clear_form()  # pylint: disable=protected-access
    tab._on_add()  # boş ad reddedilir  # pylint: disable=protected-access
    assert len(tab.tree.get_children()) == count


def test_login_role_selector_blocks_wrong_role(window):
    view = window.login_view
    view.set_role("student")
    assert "öğrenci numaranız" in view.hint.get()
    view.username.set("ogretmen1")
    view.password.set("1234")
    view.submit()
    window.update_idletasks()
    assert window.current_user is None
    view.set_role("teacher")
    view.submit()
    window.update_idletasks()
    assert window.current_user is not None and window.current_user.is_teacher


def test_registrar_enrolls_and_unenrolls_students(window, monkeypatch):
    from tkinter import messagebox  # pylint: disable=import-outside-toplevel

    monkeypatch.setattr(messagebox, "askyesno", lambda *a, **k: True)
    errors = []
    monkeypatch.setattr(messagebox, "showerror", lambda *a, **k: errors.append(a))
    _login(window, "ogrenciisleri")
    window.show_page("enrollments")
    tab = window.enrollments_tab
    course = window.course_service.list()[0]
    tab.select_course(course.id)
    service = window.enrollment_service
    before = len(service.students_of(course.id))
    outsiders = list(tab.others_tree.get_children())[:2]
    tab.others_tree.selection_set(outsiders)
    tab.enroll_selected()
    assert len(service.students_of(course.id)) == before + 2
    assert all(tab.enrolled_tree.exists(iid) for iid in outsiders)
    # Notu olmayan yeni kayıtlar çıkarılabilir; notu olan öğrenci çıkarılamaz.
    graded = next(r.student.id for r in window.grade_service.course_sheet(course.id)
                  if r.grades)
    tab.enrolled_tree.selection_set([*outsiders, str(graded)])
    tab.unenroll_selected()
    assert len(service.students_of(course.id)) == before
    assert service.is_enrolled(graded, course.id)
    assert errors and "notları var" in str(errors[0])
    tab.search_var.set("zzzz-yok")
    assert not tab.others_tree.get_children() and not tab.enrolled_tree.get_children()


def test_teacher_sees_only_own_students_and_cannot_add(window, monkeypatch):
    from tkinter import messagebox  # pylint: disable=import-outside-toplevel

    errors = []
    monkeypatch.setattr(messagebox, "showerror", lambda *a, **k: errors.append(a))
    tab, service = window.students_tab, window.student_service
    outsider = service.add("2099002", "Kayıtsız", "Öğrenci")
    _login(window, "ogretmen1")
    window.show_page("students")
    own = window.grade_service.students_of_teacher(window.current_user.id)
    assert {int(iid) for iid in tab.tree.get_children()} == {s.id for s in own}
    assert not tab.tree.exists(str(outsider.id))
    assert tab.add_button.winfo_manager() == ""
    for key, value in (("student_no", "2099003"), ("first_name", "Yeni"), ("last_name", "Kişi")):
        tab.vars[key].set(value)
    tab._on_add()  # pylint: disable=protected-access
    assert errors and not service.list("2099003")
    # Kendi öğrencisinin bilgisini Enter ile güncelleyebilir.
    tab.tree.selection_set(str(own[0].id))
    tab._on_select()  # pylint: disable=protected-access
    tab.vars["email"].set("yeni@ogrenci.okul.edu.tr")
    tab._on_enter()  # pylint: disable=protected-access
    assert service.get(own[0].id).email == "yeni@ogrenci.okul.edu.tr"
    # Öğrenci derse kaydedilince öğretmenin listesinde görünür.
    course = window.course_service.for_teacher(window.current_user.id)[0]
    window.enrollment_service.enroll(outsider.id, course.id)
    tab.refresh()
    assert tab.tree.exists(str(outsider.id))
    window.logout()

    _login(window, "ogrenciisleri")
    window.show_page("students")
    assert len(tab.tree.get_children()) == len(service.list())
    assert tab.add_button.winfo_manager() == "pack"


def test_only_registrar_can_delete_students(window, monkeypatch):
    from tkinter import messagebox  # pylint: disable=import-outside-toplevel

    monkeypatch.setattr(messagebox, "askyesno", lambda *a, **k: True)
    errors = []
    monkeypatch.setattr(messagebox, "showerror", lambda *a, **k: errors.append(a))
    tab, service = window.students_tab, window.student_service
    student = service.list()[0]

    def select_and_delete():
        window.show_page("students")
        tab.tree.selection_set(str(student.id))
        tab._on_select()  # pylint: disable=protected-access
        tab._on_delete()  # pylint: disable=protected-access

    _login(window, "ogretmen1")
    select_and_delete()
    assert tab.delete_button.winfo_manager() == ""  # düğme öğretmende görünmez
    assert errors and "Öğrenci İşleri" in str(errors[0])
    assert service.get(student.id).id == student.id
    window.logout()

    _login(window, "ogrenciisleri")
    select_and_delete()
    assert tab.delete_button.winfo_manager() == "pack"
    assert len(errors) == 1
    assert student.id not in {s.id for s in service.list()}


def test_teacher_sees_only_own_courses_read_only(window, monkeypatch):
    from tkinter import messagebox  # pylint: disable=import-outside-toplevel

    errors = []
    monkeypatch.setattr(messagebox, "askyesno", lambda *a, **k: True)
    monkeypatch.setattr(messagebox, "showerror", lambda *a, **k: errors.append(a))
    tab = window.courses_tab

    def codes(tab):
        return {tab.tree.item(iid, "values")[0] for iid in tab.tree.get_children()}

    user = _login(window, "ogretmen1") or window.current_user
    own = {course.code for course in window.course_service.for_teacher(user.id)}
    everything = {course.code for course in window.course_service.list()}
    assert own and own < everything
    window.show_page("courses")
    assert codes(window.courses_tab) == own
    # Form öğretmende görünmez; işlemler doğrudan çağrılsa da reddedilir.
    assert tab.form_card.winfo_manager() == ""
    tab.tree.selection_set(tab.tree.get_children()[0])
    tab._on_select()  # pylint: disable=protected-access
    tab.vars["name"].set("Değişti")
    for action in (tab._on_add, tab._on_update, tab._on_delete):  # pylint: disable=protected-access
        action()
    assert len(errors) == 3 and "Öğrenci İşleri" in str(errors[0])
    assert {c.code for c in window.course_service.list()} == everything
    assert not window.course_service.list("Değişti")
    window.show_page("reports")
    assert "Yalnızca" in window.reports_tab.preview.get("1.0", "end")
    window.logout()

    _login(window, "ogrenciisleri")
    window.show_page("courses")
    assert codes(window.courses_tab) == everything
    assert tab.form_card.winfo_manager() == "grid"
