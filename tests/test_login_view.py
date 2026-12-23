"""Giriş ekranı: demo modunda da hesap listesi göstermez, giriş elle yapılır."""

import tkinter as tk

import pytest

import main


def _tk_available() -> bool:
    try:
        tk.Tk().destroy()
        return True
    except tk.TclError:
        return False


pytestmark = pytest.mark.skipif(not _tk_available(), reason="Ekran (Tk) yok")


@pytest.fixture()
def window(tmp_path):
    from app.ui.app_window import AppWindow  # pylint: disable=import-outside-toplevel

    path = tmp_path / "demo.db"
    db = main.prepare_database(main.build_parser().parse_args(["--demo", "--db", str(path)]))
    app = AppWindow(db, db_path=str(path))
    app.update()
    yield app
    app._on_close()  # pylint: disable=protected-access


def _texts(widget) -> list[str]:
    """Widget ağacında görünen bütün yazılar."""
    found = [str(widget.cget("text"))] if "text" in widget.keys() else []
    for child in widget.winfo_children():
        found += _texts(child)
    return found


def test_login_page_never_lists_demo_accounts(window):
    shown = " ".join(_texts(window.login_view)).lower()
    assert "sisteme giriş" in shown
    for secret in ("demo", "1234", "ogretmen1", "ogrenci1", "ogrenciisleri", "kopyala"):
        assert secret not in shown
    assert window.login_view.username.get() == "" and window.login_view.password.get() == ""


def test_typed_credentials_and_enter_log_in(window):
    view = window.login_view
    for username, role in (("ogrenci3", "student"), ("ogretmen1", "teacher"),
                           ("ogrenciisleri", "registrar")):
        view.set_role(role)
        view.username.set(username)
        view.password.set("1234")
        view.pass_entry.focus_force()
        window.update()
        view.pass_entry.event_generate("<Return>")
        window.update()
        assert window.current_user is not None
        assert (window.current_user.username, window.current_user.role) == (username, role)
        window.logout()
        assert window.current_user is None
