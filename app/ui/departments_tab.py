"""Bölüm tanımları ekranı (Öğrenci İşleri): form + liste."""

import tkinter as tk
from tkinter import messagebox, ttk

from app.errors import AppError
from app.ui.common import clear_tree, form_actions, make_tree, page_header, show_error
from app.ui.forms import Form, FormField, handle_errors
from app.ui.theme import grid_card


class DepartmentsTab(ttk.Frame):
    COLUMNS = (
        ("name", "Bölüm Adı", 360, "w"),
        ("students", "Öğrenci Sayısı", 120, "center"),
    )

    def __init__(self, parent, app):
        super().__init__(parent, padding=(24, 16))
        self.app = app
        self.service = app.department_service
        self.selected_id: int | None = None
        self.name_var = tk.StringVar()
        self.count_var = tk.StringVar(value="0 bölüm")
        self._build()

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        page_header(self, "Bölümler", self.count_var)

        card = grid_card(self, 1, 0, sticky="ew", pady=(0, 12))
        card.columnconfigure(0, weight=1)
        title = ttk.Frame(card, style="Card.TFrame")
        title.grid(row=0, column=0, sticky="ew")
        ttk.Label(title, text="Bölüm Bilgisi", style="CardTitle.TLabel").pack(side="left")
        ttk.Label(title, text="* zorunlu alan · Enter ekler", style="CardMuted.TLabel").pack(
            side="right")
        body = ttk.Frame(card, style="Card.TFrame")
        body.grid(row=1, column=0, sticky="ew")
        body.columnconfigure(1, weight=1)
        self.form = Form(body)
        self.name_entry = ttk.Entry(body, textvariable=self.name_var)
        self.form.add("name", FormField(body, "Bölüm Adı", self.name_entry, 0, 0,
                                        required=True), "Bölüm adı")
        self.form.place_message(row=8, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.name_entry.bind("<Return>", lambda _e: self._on_add())
        self.name_entry.bind("<KP_Enter>", lambda _e: self._on_add())
        footer = ttk.Frame(card, style="Card.TFrame")
        footer.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        form_actions(footer, self._on_add, self._on_update, self._on_delete,
                     self._clear_form).pack(side="left")
        ttk.Label(footer, text="Bölüm adı değişince o bölümdeki öğrencilerin kaydı da "
                               "güncellenir.", style="CardMuted.TLabel").pack(side="right")

        listing = grid_card(self, 2, 0, sticky="nsew")
        listing.columnconfigure(0, weight=1)
        listing.rowconfigure(1, weight=1)
        ttk.Label(listing, text="Öğrencisi olan bölüm silinemez; önce öğrencilerin bölümünü "
                                "değiştirin.", style="CardMuted.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 10))
        container, self.tree = make_tree(listing, self.COLUMNS, height=13)
        container.grid(row=1, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    # --------------------------------------------------------------- eylemler
    def _need_selection(self) -> bool:
        if self.selected_id is None:
            messagebox.showinfo("Seçim gerekli", "Önce listeden bir bölüm seçin.", parent=self)
            return True
        return False

    def _on_add(self) -> None:
        department = handle_errors(self.form, lambda: self.service.add(self.name_var.get()))
        if department is not None:
            self._clear_form()
            self.app.notify_change(f"Bölüm eklendi: {department.name}")

    def _on_update(self) -> None:
        if self._need_selection():
            return
        department = handle_errors(self.form, lambda: self.service.rename(
            self.selected_id, self.name_var.get()))
        if department is not None:
            self.app.notify_change(f"Bölüm güncellendi: {department.name}")

    def _on_delete(self) -> None:
        if self._need_selection():
            return
        try:
            department = self.service.get(self.selected_id)
        except AppError as exc:
            show_error(self, exc)
            return
        if not messagebox.askyesno("Bölümü sil", f"{department.name} bölümü silinecek. "
                                                 "Devam edilsin mi?", parent=self):
            return
        try:
            self.service.delete(self.selected_id)
        except AppError as exc:
            show_error(self, exc)
            return
        self._clear_form()
        self.app.notify_change(f"Bölüm silindi: {department.name}")

    def _on_select(self, _event=None) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        self.selected_id = int(selection[0])
        try:
            department = self.service.get(self.selected_id)
        except AppError as exc:
            show_error(self, exc)
            return
        self.form.clear_errors()
        self.name_var.set(department.name)

    def _clear_form(self) -> None:
        self.name_var.set("")
        self.selected_id = None
        self.form.clear_errors()
        if self.tree.selection():
            self.tree.selection_remove(*self.tree.selection())

    def reset(self) -> None:
        self._clear_form()

    # ----------------------------------------------------------------- yenile
    def refresh(self) -> None:
        departments = self.service.list()
        clear_tree(self.tree)
        for department in departments:
            self.tree.insert("", "end", iid=str(department.id),
                             values=(department.name, department.student_count))
        self.count_var.set(f"{len(departments)} bölüm")
        if self.selected_id is not None:
            if self.tree.exists(str(self.selected_id)):
                self.tree.selection_set(str(self.selected_id))
            else:
                self._clear_form()
