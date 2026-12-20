"""Excel (xlsx) dışa aktarma (#16)."""

from openpyxl import load_workbook

from app.services.attendance_service import AttendanceService
from app.services.excel_export import Sheet, excel_safe, write_workbook


def _cells(path, sheet=None):
    workbook = load_workbook(path)
    ws = workbook[sheet] if sheet else workbook.active
    return [tuple(row) for row in ws.iter_rows(values_only=True)]


def test_student_xlsx(sample, report_service, tmp_path):
    path = report_service.student_xlsx(sample.student.id, tmp_path / "karne.xlsx")
    rows = _cells(path)
    assert rows[0][0] == "Öğrenci Karnesi"
    assert ("Öğrenci No", "2026001") == tuple(rows[1][:2])
    assert ("Ad Soyad", "Elif Yılmaz") == tuple(rows[2][:2])
    header = rows.index(next(r for r in rows if r[0] == "Ders Kodu"))
    data = rows[header + 1:]
    assert [r[0] for r in data] == ["BIL101", "MAT101"]
    assert data[0][3] == 68.0 and data[0][4] == "DC" and data[0][6] == "Geçti"


def test_class_xlsx_has_two_sheets(sample, report_service, tmp_path):
    path = report_service.class_xlsx(tmp_path / "alt klasör" / "sınıf.xlsx")
    workbook = load_workbook(path)
    assert workbook.sheetnames == ["Sınıf Özeti", "Ders Sonuçları"]
    details = _cells(path, "Ders Sonuçları")
    assert sum(1 for r in details if r[0] == "2026001") == 2


def test_attendance_xlsx(sample, db, report_service, tmp_path):
    service = AttendanceService(db)
    for week in range(1, 6):
        service.record(sample.student.id, sample.course.id, week, present=False)
    service.record(sample.student.id, sample.course.id, 6, present=True)
    rows = _cells(report_service.attendance_xlsx(sample.course.id, tmp_path / "d.xlsx"))
    header = next(r for r in rows if r[0] == "Öğrenci No")
    data = rows[rows.index(header) + 1]
    assert header[2] == "H1" and header[-2:] == ("Devamsız Hafta", "Durum")
    assert data[2:8] == ("-", "-", "-", "-", "-", "+")
    assert data[-2:] == (5, "Devamsızlıktan Kaldı")


def test_formula_injection_is_neutralised(student_service, report_service, tmp_path):
    student = student_service.add("2026777", "=HYPERLINK(\"x\")", "Test")
    rows = _cells(report_service.student_xlsx(student.id, tmp_path / "k.xlsx"))
    assert rows[2][1].startswith("'=")
    assert excel_safe("=1+1") == "'=1+1" and excel_safe(5) == 5 and excel_safe("-") == "-"


def test_write_workbook_truncates_long_titles(tmp_path):
    path = write_workbook(tmp_path / "x.xlsx", [Sheet("A" * 40, ["Kolon"], [[1]])])
    assert load_workbook(path).sheetnames == ["A" * 31]
