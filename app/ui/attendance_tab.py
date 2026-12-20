"""Devamsızlık ekranı: haftalık yoklama ve sınırı aşan öğrencilerin işaretlenmesi."""

from __future__ import annotations

import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from app import config
from app.errors import AppError
from app.ui.common import clear_tree, make_tree, page_header, show_error
from app.ui.theme import grid_card, status_tone

PRESENT, ABSENT = "Geldi", "Gelmedi"


class AttendanceTab(ttk.Frame):
    COLUMNS = (
        ("no", "Öğrenci No", 110, "w"),
        ("name", "Ad Soyad", 220, "w"),
        ("week", "Bu Hafta", 100, "center"),
        ("absent", "Devamsız Hafta", 120, "center"),
        ("status", "Durum", 170, "w"),
    )

    def __init__(self, parent, app):
        super().__init__(parent, padding=(24, 16))
        self.app = app
        self.service = app.attendance_service
        self.info_var = tk.StringVar()
        self.course_var = tk.StringVar()
        self.week_var = tk.StringVar(value="1")
        self.courses: dict[str, object] = {}
        self.marks: dict[int, bool] = {}
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        page_header(self, "Devamsızlık", self.info_var)
        self._build()

    def _build(self) -> None:
        filters = grid_card(self, 1, 0, sticky="ew", pady=(0, 12))
        ttk.Label(filters, text="Ders", style="CardField.TLabel").grid(row=0, column=0,
                                                                       padx=(0, 8))
        self.course_combo = ttk.Combobox(filters, textvariable=self.course_var,
                                         state="readonly", width=40)
        self.course_combo.grid(row=0, column=1)
        self.course_combo.bind("<<ComboboxSelected>>", lambda _e: self.load())
        ttk.Label(filters, text="Hafta", style="CardField.TLabel").grid(row=0, column=2,
                                                                        padx=(18, 8))
        self.week_spin = ttk.Spinbox(filters, from_=1, to=config.TERM_WEEKS,
                                     textvariable=self.week_var, width=5, state="readonly",
                                     command=self.load)
        self.week_spin.grid(row=0, column=3)
        ttk.Label(filters,
                  text=(f"Sınır: en fazla {config.MAX_ABSENT_WEEKS} hafta devamsızlık "
                        f"({config.TERM_WEEKS} haftanın %{int(config.ABSENCE_LIMIT_RATIO * 100)}"
                        "'u). Aşan öğrenci dersten DZ alır."),
                  style="CardMuted.TLabel").grid(row=0, column=4, sticky="e", padx=(18, 0))
        filters.columnconfigure(4, weight=1)

        listing = grid_card(self, 2, 0, sticky="nsew")
        listing.columnconfigure(0, weight=1)
        listing.rowconfigure(0, weight=1)
        holder, self.tree = make_tree(listing, self.COLUMNS, height=12)
        holder.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<Double-1>", lambda _e: self.toggle())
        self.tree.bind("<space>", lambda _e: self.toggle())
        for tone, foreground in (("success", "#14532D"), ("danger", "#93000A"),
                                 ("warning", "#78350F")):
            self.tree.tag_configure(tone, foreground=foreground)
        actions = ttk.Frame(listing, style="Card.TFrame")
        actions.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        ttk.Label(actions, text="Çift tıklama veya Boşluk tuşu: Geldi / Gelmedi.",
                  style="CardMuted.TLabel").pack(side="left")
        ttk.Button(actions, text="Excel'e Aktar", command=self.export).pack(side="right")
        ttk.Button(actions, text="Yoklamayı Kaydet", style="Accent.TButton",
                   command=self.save).pack(side="right", padx=(0, 6))

    # ------------------------------------------------------------- veri
    def selected_course(self):
        return self.courses.get(self.course_var.get())

    def refresh(self) -> None:
        user = self.app.current_user
        try:
            courses = self.app.course_service.for_teacher(user.id if user else None)
        except AppError as exc:
            show_error(self, exc)
            return
        self.courses = {course.label: course for course in courses}
        self.course_combo["values"] = list(self.courses)
        if self.course_var.get() not in self.courses:
            self.course_var.set(next(iter(self.courses), ""))
        self.load()

    def load(self) -> None:
        course = self.selected_course()
        clear_tree(self.tree)
        self.marks = {}
        if course is None:
            self.info_var.set("Ders yok")
            return
        try:
            week = int(self.week_var.get())
            summary = self.service.course_summary(course.id)
            recorded = self.service.week_marks(course.id, week)
        except (AppError, ValueError) as exc:
            show_error(self, exc)
            return
        flagged = 0
        for row in summary:
            present = recorded.get(row.student.id, True)
            self.marks[row.student.id] = present
            flagged += row.over_limit
            self.tree.insert("", "end", iid=str(row.student.id), values=(
                row.student.student_no, row.student.full_name,
                PRESENT if present else ABSENT, row.absent_weeks, row.status),
                tags=(status_tone("kaldı" if row.over_limit else "geçti"),))
        self.info_var.set(f"{len(summary)} öğrenci · {flagged} öğrenci sınırı aştı")

    def toggle(self) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        student_id = int(selection[0])
        self.marks[student_id] = not self.marks.get(student_id, True)
        values = list(self.tree.item(selection[0], "values"))
        values[2] = PRESENT if self.marks[student_id] else ABSENT
        self.tree.item(selection[0], values=values)

    def save(self) -> None:
        course = self.selected_course()
        if course is None:
            return
        absent = [sid for sid, present in self.marks.items() if not present]
        try:
            count = self.service.record_week(course.id, self.week_var.get(), absent)
        except AppError as exc:
            show_error(self, exc, "Yoklama kaydedilemedi")
            return
        self.load()
        self.app.set_status(
            f"{course.code} · {self.week_var.get()}. hafta yoklaması kaydedildi "
            f"({count} öğrenci, {len(absent)} devamsız).")

    def export(self) -> None:
        course = self.selected_course()
        if course is None:
            return
        config.EXPORT_DIR.mkdir(parents=True, exist_ok=True)
        path = filedialog.asksaveasfilename(
            parent=self, title="Devamsızlık listesini Excel olarak kaydet",
            initialdir=str(config.EXPORT_DIR),
            initialfile=f"devamsizlik_{course.code}_{date.today():%Y%m%d}.xlsx",
            defaultextension=".xlsx",
            filetypes=[("Excel dosyası", "*.xlsx"), ("Tüm dosyalar", "*.*")])
        if not path:
            return
        try:
            target = self.app.report_service.attendance_xlsx(course.id, Path(path))
        except (AppError, OSError) as exc:
            show_error(self, exc, "Rapor kaydedilemedi")
            return
        self.app.set_status(f"Rapor kaydedildi: {target}")
        messagebox.showinfo("Rapor hazır", f"Rapor kaydedildi:\n{target}", parent=self)
