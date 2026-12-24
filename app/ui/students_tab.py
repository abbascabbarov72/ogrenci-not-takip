"""Öğrenci kayıtları ekranı (form + liste + portal hesabı)."""

import tkinter as tk
from tkinter import messagebox, ttk

from app.errors import AppError
from app.ui.common import clear_tree, make_tree, page_header, show_error
from app.ui.dialogs import StudentPasswordDialog
from app.ui.forms import Form, FormField, handle_errors
from app.ui.theme import grid_card
from app.validators import CLASS_YEARS

NO_CLASS = ""


class StudentsTab(ttk.Frame):
    COLUMNS = (
        ("no", "Öğrenci No", 100, "w"),
        ("name", "Ad Soyad", 180, "w"),
        ("class", "Sınıf", 60, "center"),
        ("department", "Bölüm", 220, "w"),
        ("email", "E-posta", 210, "w"),
        ("account", "Hesap", 70, "center"),
    )
    KEYS = ("student_no", "first_name", "last_name", "department", "class_year", "email")

    def __init__(self, parent, app):
        super().__init__(parent, padding=(24, 16))
        self.app = app
        self.service = app.student_service
        self.selected_id: int | None = None
        self.accounts: dict[int, str] = {}  # öğrenci id -> kullanıcı adı
        self.vars = {key: tk.StringVar() for key in self.KEYS}
        self.search_var = tk.StringVar()
        self.count_var = tk.StringVar(value="0 öğrenci")
        self.account_var = tk.StringVar(value="Öğrenci seçilmedi")
        self.hint_var = tk.StringVar()
        self.enter_var = tk.StringVar()
        self._build()
        self.search_var.trace_add("write", lambda *_: self._reload())

    # -------------------------------------------------------------- görünüm
    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        page_header(self, "Öğrenciler", self.count_var)

        card = grid_card(self, 1, 0, sticky="ew", pady=(0, 12))
        card.columnconfigure(0, weight=1)
        title = ttk.Frame(card, style="Card.TFrame")
        title.grid(row=0, column=0, sticky="ew")
        ttk.Label(title, text="Öğrenci Bilgileri", style="CardTitle.TLabel").pack(side="left")
        ttk.Label(title, textvariable=self.enter_var, style="CardMuted.TLabel").pack(
            side="right")
        body = ttk.Frame(card, style="Card.TFrame")
        body.grid(row=1, column=0, sticky="ew")
        for column in (1, 3, 5):
            body.columnconfigure(column, weight=1)
        self.form = Form(body)
        add = self.form.add
        add("student_no", FormField(body, "Öğrenci No", ttk.Entry(
            body, textvariable=self.vars["student_no"], width=14), 0, 0, required=True),
            "Öğrenci numarası")
        add("first_name", FormField(body, "Ad", ttk.Entry(
            body, textvariable=self.vars["first_name"]), 0, 2, required=True), "Ad")
        add("last_name", FormField(body, "Soyad", ttk.Entry(
            body, textvariable=self.vars["last_name"]), 0, 4, required=True), "Soyad")
        self.department_combo = ttk.Combobox(body, textvariable=self.vars["department"])
        add("department", FormField(body, "Bölüm", self.department_combo, 1, 0), "Bölüm")
        add("class_year", FormField(body, "Sınıf", ttk.Combobox(
            body, textvariable=self.vars["class_year"], state="readonly", width=8,
            values=[NO_CLASS] + [str(year) for year in CLASS_YEARS]), 1, 2), "Sınıf")
        add("email", FormField(body, "E-posta", ttk.Entry(
            body, textvariable=self.vars["email"]), 1, 4), "E-posta")
        self.form.place_message(row=8, column=0, columnspan=6, sticky="ew", pady=(8, 0))
        for widget in self.form.widgets():
            widget.bind("<Return>", lambda _e: self._on_enter())
            widget.bind("<KP_Enter>", lambda _e: self._on_enter())

        footer = ttk.Frame(card, style="Card.TFrame")
        footer.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        actions = ttk.Frame(footer, style="Card.TFrame")
        actions.pack(side="left")
        # "Ekle" ve "Sil" yalnızca Öğrenci İşleri'nde görünür; bkz. _apply_permissions.
        self.add_button = ttk.Button(actions, text="Ekle", style="Accent.TButton",
                                     command=self._on_add)
        self.update_button = ttk.Button(actions, text="Güncelle", command=self._on_update)
        self.update_button.pack(side="left")
        ttk.Button(actions, text="Formu Temizle", command=self._clear_form).pack(
            side="left", padx=(6, 0))
        self.delete_button = ttk.Button(actions, text="Sil", style="Danger.TButton",
                                        command=self._on_delete)
        account = ttk.Frame(footer, style="Card.TFrame")
        account.pack(side="right")
        ttk.Label(account, text="Portal hesabı:", style="CardField.TLabel").pack(side="left")
        ttk.Label(account, textvariable=self.account_var, style="CardMuted.TLabel").pack(
            side="left", padx=(6, 10))
        self.account_button = ttk.Button(
            account, text="Hesap Oluştur", command=self._manage_account)
        self.account_button.pack(side="left")
        self.account_button.state(["disabled"])

        listing = grid_card(self, 2, 0, sticky="nsew")
        listing.columnconfigure(0, weight=1)
        listing.rowconfigure(1, weight=1)
        self._build_search_bar(listing)
        container, self.tree = make_tree(listing, self.COLUMNS, height=13)
        container.grid(row=1, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    def _build_search_bar(self, listing) -> None:
        toolbar = ttk.Frame(listing, style="Card.TFrame")
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ttk.Label(toolbar, text="Ara:", style="Card.TLabel").pack(side="left")
        ttk.Entry(toolbar, textvariable=self.search_var, width=32).pack(side="left", padx=(8, 0))
        ttk.Label(toolbar, textvariable=self.hint_var, style="CardMuted.TLabel").pack(
            side="right")

    # ----------------------------------------------------------------- yetki
    def can_manage(self) -> bool:
        """Öğrenci ekleme ve silme yalnızca Öğrenci İşleri'nin yetkisindedir."""
        user = self.app.current_user
        return user is not None and user.is_registrar

    def _apply_permissions(self) -> None:
        if self.can_manage():
            self.add_button.pack(side="left", before=self.update_button, padx=(0, 6))
            self.delete_button.pack(side="left", padx=(24, 0))
            self.enter_var.set("* zorunlu alan · Enter ekler")
            self.hint_var.set("İpucu: Güncelleme veya silme işlemi için listeden bir "
                              "öğrenci seçin.")
        else:
            self.add_button.pack_forget()
            self.delete_button.pack_forget()
            self.enter_var.set("* zorunlu alan · Enter günceller")
            self.hint_var.set("Derslerinizi alan öğrenciler. Ekleme ve silmeyi "
                              "Öğrenci İşleri yapar.")

    def _on_enter(self) -> None:
        if self.can_manage():
            self._on_add()
        else:
            self._on_update()

    # --------------------------------------------------------------- eylemler
    def _values(self) -> dict:
        return {key: var.get() for key, var in self.vars.items()}

    def _on_add(self) -> None:
        if not self.can_manage():
            show_error(self, AppError("Öğrenci ekleme yetkisi yalnızca Öğrenci İşleri'ndedir."))
            return
        student = handle_errors(self.form, lambda: self.service.add(**self._values()))
        if student is not None:
            self._clear_form()
            self.app.notify_change(f"Öğrenci eklendi: {student.full_name}")

    def _on_update(self) -> None:
        if self.selected_id is None:
            messagebox.showinfo("Seçim gerekli", "Önce listeden bir öğrenci seçin.", parent=self)
            return
        student = handle_errors(self.form, lambda: self.service.update(
            self.selected_id, **self._values()))
        if student is not None:
            self.app.notify_change(f"Öğrenci güncellendi: {student.full_name}")

    def _on_delete(self) -> None:
        if not self.can_manage():
            show_error(self, AppError("Öğrenci silme yetkisi yalnızca Öğrenci İşleri'ndedir."))
            return
        if self.selected_id is None:
            messagebox.showinfo("Seçim gerekli", "Önce listeden bir öğrenci seçin.", parent=self)
            return
        try:
            student = self.service.get(self.selected_id)
        except AppError as exc:
            show_error(self, exc)
            return
        confirmed = messagebox.askyesno(
            "Öğrenciyi sil",
            f"{student.full_name} ({student.student_no}), tüm notları ve portal hesabı "
            "silinecek.\nBu işlem geri alınamaz. Devam edilsin mi?",
            parent=self,
        )
        if not confirmed:
            return
        try:
            self.service.delete(self.selected_id)
        except AppError as exc:
            show_error(self, exc)
            return
        self._clear_form()
        self.app.notify_change(f"Öğrenci silindi: {student.full_name}")

    def _manage_account(self) -> None:
        if self.selected_id is None:
            return
        student = self.service.get(self.selected_id)
        has_account = self.selected_id in self.accounts
        dialog = StudentPasswordDialog(self, self.app.auth_service, student, has_account)
        self.wait_window(dialog)
        if dialog.result:
            verb = "şifresi sıfırlandı" if has_account else "portal hesabı oluşturuldu"
            self.app.notify_change(f"{student.full_name}: {verb} "
                                   f"(kullanıcı adı {dialog.result.username}).")

    def _on_select(self, _event=None) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        self.selected_id = int(selection[0])
        try:
            student = self.service.get(self.selected_id)
        except AppError as exc:
            show_error(self, exc)
            return
        self.form.clear_errors()
        self.vars["student_no"].set(student.student_no)
        self.vars["first_name"].set(student.first_name)
        self.vars["last_name"].set(student.last_name)
        self.vars["department"].set(student.department)
        self.vars["class_year"].set(str(student.class_year or NO_CLASS))
        self.vars["email"].set(student.email)
        self._show_account(student)

    def _show_account(self, student=None) -> None:
        if student is None:
            self.account_var.set("Öğrenci seçilmedi")
            self.account_button.configure(text="Hesap Oluştur")
            self.account_button.state(["disabled"])
            return
        self.account_button.state(["!disabled"])
        if student.id in self.accounts:
            self.account_var.set(f"Var (kullanıcı adı {self.accounts[student.id]})")
            self.account_button.configure(text="Şifre Sıfırla")
        else:
            self.account_var.set("Yok")
            self.account_button.configure(text="Hesap Oluştur")

    def _clear_form(self) -> None:
        for var in self.vars.values():
            var.set("")
        self.selected_id = None
        self.form.clear_errors()
        self._show_account(None)
        if self.tree.selection():
            self.tree.selection_remove(*self.tree.selection())

    def reset(self) -> None:
        self.search_var.set("")
        self._clear_form()

    # ----------------------------------------------------------------- yenile
    def refresh(self) -> None:
        self._apply_permissions()
        self.department_combo["values"] = self.service.departments()
        self._reload()

    def _reload(self) -> None:
        try:
            students = self.service.list(self.search_var.get())
            teacher = self.app.scope_teacher()
            if teacher is not None:  # öğretmen yalnızca derslerini alan öğrencileri görür
                own = {s.id for s in self.app.grade_service.students_of_teacher(teacher.id)}
                students = [student for student in students if student.id in own]
            self.accounts = {int(row["student_id"]): row["username"] for row in self.app.db.query(
                "SELECT student_id, username FROM users WHERE student_id IS NOT NULL")}
        except AppError as exc:
            show_error(self, exc)
            return
        clear_tree(self.tree)
        for student in students:
            self.tree.insert("", "end", iid=str(student.id), values=(
                student.student_no, student.full_name,
                f"{student.class_year}." if student.class_year else "-",
                student.department, student.email,
                "Var" if student.id in self.accounts else "Yok"))
        self.count_var.set(f"{len(students)} öğrenci")
        if self.selected_id is not None:
            if self.tree.exists(str(self.selected_id)):
                self.tree.selection_set(str(self.selected_id))
            else:
                self._clear_form()
