"""Ders kayıtları ekranı (Öğrenci İşleri): öğrenciyi derse kaydetme ve kayıttan çıkarma.

Solda seçilen derse kayıtlı öğrenciler, sağda kayıtlı olmayanlar listelenir.
Birden fazla öğrenci (Ctrl/Shift ile) birlikte kaydedilebilir veya çıkarılabilir.
"""

import tkinter as tk
from tkinter import messagebox, ttk

from app.errors import AppError
from app.ui.common import clear_tree, make_tree, page_header, show_error
from app.ui.theme import grid_card


class EnrollmentsTab(ttk.Frame):
    COLUMNS = (
        ("student_no", "Numara", 80, "w"),
        ("name", "Ad Soyad", 140, "w"),
        ("department", "Bölüm", 160, "w"),
        ("class_year", "Sınıf", 50, "center"),
    )

    def __init__(self, parent, app):
        super().__init__(parent, padding=(24, 16))
        self.app = app
        self.courses: dict[str, int] = {}
        self.course_var = tk.StringVar()
        self.search_var = tk.StringVar()
        self.info_var = tk.StringVar(value="Ders seçin")
        self.enrolled_var = tk.StringVar(value="Derse kayıtlı öğrenciler")
        self.others_var = tk.StringVar(value="Kayıtlı olmayan öğrenciler")
        self._build()
        self.search_var.trace_add("write", lambda *_: self._reload())

    # -------------------------------------------------------------- görünüm
    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        page_header(self, "Ders Kayıtları", self.info_var)

        top = grid_card(self, 1, 0, sticky="ew", pady=(0, 12))
        top.columnconfigure(1, weight=1)
        ttk.Label(top, text="Ders", style="CardField.TLabel").grid(row=0, column=0, sticky="w")
        self.course_combo = ttk.Combobox(top, textvariable=self.course_var, state="readonly")
        self.course_combo.grid(row=0, column=1, sticky="ew", padx=(10, 16))
        self.course_combo.bind("<<ComboboxSelected>>", lambda _e: self._reload())
        search_label = ttk.Label(top, text="Öğrenci ara", style="CardField.TLabel")
        search_label.grid(row=0, column=2, sticky="w")
        search = ttk.Entry(top, textvariable=self.search_var, width=26)
        search.grid(row=0, column=3, padx=(10, 0))
        ttk.Label(top, text="Birden fazla öğrenci için Ctrl veya Shift ile seçin. Notu olan "
                            "öğrenci dersten çıkarılamaz.", style="CardMuted.TLabel").grid(
            row=1, column=0, columnspan=4, sticky="w", pady=(8, 0))

        lists = ttk.Frame(self)
        lists.grid(row=2, column=0, sticky="nsew")
        lists.columnconfigure((0, 2), weight=1, uniform="list")
        lists.rowconfigure(0, weight=1)
        self.enrolled_tree = self._list(lists, 0, self.enrolled_var)
        buttons = ttk.Frame(lists)
        buttons.grid(row=0, column=1, padx=10)
        ttk.Button(buttons, text="← Derse Kaydet", style="Accent.TButton",
                   command=self.enroll_selected).pack(fill="x")
        ttk.Button(buttons, text="Kayıttan Çıkar →", style="Danger.TButton",
                   command=self.unenroll_selected).pack(fill="x", pady=(10, 0))
        self.others_tree = self._list(lists, 2, self.others_var)
        self.others_tree.bind("<Double-1>", lambda _e: self.enroll_selected())
        self.enrolled_tree.bind("<Delete>", lambda _e: self.unenroll_selected())

    def _list(self, parent, column: int, title_var: tk.StringVar) -> ttk.Treeview:
        card = grid_card(parent, 0, column, sticky="nsew")
        card.columnconfigure(0, weight=1)
        card.rowconfigure(1, weight=1)
        ttk.Label(card, textvariable=title_var, style="CardTitle.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 8))
        container, tree = make_tree(card, self.COLUMNS, height=14)
        tree.configure(selectmode="extended")
        container.grid(row=1, column=0, sticky="nsew")
        return tree

    # --------------------------------------------------------------- eylemler
    def course_id(self) -> int | None:
        return self.courses.get(self.course_var.get())

    def select_course(self, course_id: int) -> None:
        label = next((text for text, cid in self.courses.items() if cid == course_id), "")
        self.course_var.set(label)
        self._reload()

    def _chosen(self, tree: ttk.Treeview, message: str) -> list[int]:
        if self.course_id() is None:
            messagebox.showinfo("Ders seçin", "Önce üstten bir ders seçin.", parent=self)
            return []
        ids = [int(iid) for iid in tree.selection()]
        if not ids:
            messagebox.showinfo("Öğrenci seçin", message, parent=self)
        return ids

    def enroll_selected(self) -> None:
        ids = self._chosen(self.others_tree, "Sağdaki listeden derse kaydedilecek "
                                             "öğrenciyi seçin.")
        self._apply(ids, self.app.enrollment_service.enroll, "derse kaydedildi")

    def unenroll_selected(self) -> None:
        ids = self._chosen(self.enrolled_tree, "Soldaki listeden kayıttan çıkarılacak "
                                               "öğrenciyi seçin.")
        if ids and not messagebox.askyesno(
                "Kayıttan çıkar", f"{len(ids)} öğrenci bu dersten çıkarılacak. "
                                  "Devam edilsin mi?", parent=self):
            return
        self._apply(ids, self.app.enrollment_service.unenroll, "kayıttan çıkarıldı")

    def _apply(self, ids: list[int], action, verb: str) -> None:
        if not ids:
            return
        course_id = self.course_id()
        done, failed = 0, []
        for student_id in ids:
            try:
                action(student_id, course_id)
                done += 1
            except AppError as exc:
                student = self.app.student_service.get(student_id)
                failed.append(f"{student.label}: {exc}")
        if failed:
            show_error(self, AppError("\n".join(failed)), title="Bazı kayıtlar değişmedi")
        if done:
            course = self.course_var.get().split("  (", maxsplit=1)[0]
            self.app.notify_change(f"{done} öğrenci {verb}: {course}")
        else:
            self._reload()

    def reset(self) -> None:
        self.search_var.set("")

    # ----------------------------------------------------------------- yenile
    def refresh(self) -> None:
        self.courses = {}
        for course in self.app.course_service.list():
            semester = f"  ({course.semester})" if course.semester else ""
            self.courses[f"{course.label}{semester}"] = course.id
        self.course_combo["values"] = list(self.courses)
        if self.course_var.get() not in self.courses:
            self.course_var.set(next(iter(self.courses), ""))
        self._reload()

    def _reload(self) -> None:
        course_id = self.course_id()
        clear_tree(self.enrolled_tree)
        clear_tree(self.others_tree)
        if course_id is None:
            self.info_var.set("Henüz ders yok" if not self.courses else "Ders seçin")
            return
        try:
            enrolled = self.app.enrollment_service.students_of(course_id)
            everyone = self.app.student_service.list(self.search_var.get())
        except AppError as exc:
            show_error(self, exc)
            return
        enrolled_ids = {s.id for s in enrolled}
        query = self.search_var.get().strip()
        visible = {s.id for s in everyone}
        shown_enrolled = [s for s in enrolled if not query or s.id in visible]
        others = [s for s in everyone if s.id not in enrolled_ids]
        for tree, students in ((self.enrolled_tree, shown_enrolled), (self.others_tree, others)):
            for student in students:
                tree.insert("", "end", iid=str(student.id), values=(
                    student.student_no, student.full_name, student.department or "-",
                    student.class_year or "-"))
        self.enrolled_var.set(f"Derse kayıtlı öğrenciler ({len(enrolled)})")
        self.others_var.set(f"Kayıtlı olmayan öğrenciler ({len(others)})")
        self.info_var.set(f"{len(enrolled)} kayıtlı öğrenci")
