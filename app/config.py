"""Uygulama genelinde kullanılan sabitler ve varsayılan yollar."""

from pathlib import Path

APP_NAME = "Öğrenci Not Takip Sistemi"
APP_VERSION = "2.1.0"

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
EXPORT_DIR = BASE_DIR / "cikti"
DEFAULT_DB_PATH = DATA_DIR / "notlar.db"
DEMO_DB_PATH = DATA_DIR / "demo.db"

EXAM_TYPES = ("Vize", "Final", "Ödev", "Proje")
DEFAULT_WEIGHTS = {"Vize": 40.0, "Final": 60.0, "Ödev": 20.0, "Proje": 30.0}
SEMESTERS = (
    "2025-Güz",
    "2025-Bahar",
    "2026-Güz",
    "2026-Bahar",
    "2027-Güz",
    "2027-Bahar",
)

CSV_ENCODING = "utf-8-sig"
CSV_DELIMITER = ";"

# Devamsızlık kuralları: bir dönem 14 haftadır; derslerin en az %70'ine devam
# zorunludur. Devamsız hafta sayısı sınırı aşan öğrenci dersten "DZ"
# (devamsızlıktan kaldı) olarak işaretlenir ve ders GNO'ya 0 katsayıyla girer.
TERM_WEEKS = 14
ABSENCE_LIMIT_RATIO = 0.30
MAX_ABSENT_WEEKS = int(TERM_WEEKS * ABSENCE_LIMIT_RATIO)  # 4 hafta
ABSENCE_LETTER = "DZ"

# Hesap rolleri ve arayüzde görünen adları.
ROLE_LABELS = {
    "teacher": "Öğretmen",
    "student": "Öğrenci",
    "registrar": "Öğrenci İşleri",
}
