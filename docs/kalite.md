# Kod Kalitesi ve Test Raporu

Ölçüm tarihi: **20.12.2026** · Sürüm: **2.1.0** · Ortam: **Windows 11 / Python 3.12.10** (CI: Ubuntu + Windows × 3.11/3.12/3.13)

| Araç | Sürüm | Amaç |
| --- | --- | --- |
| pytest | 9.2.0 | Birim, entegrasyon ve GUI testleri |
| pytest-cov / coverage | 7.1.0 / 7.17.0 | Satır kapsamı |
| flake8 | 7.5.0 | PEP 8, kullanılmayan import, karmaşıklık |
| pylint | 4.1.3 | Statik analiz ve kalite puanı |
| bandit | 1.9.4 | Güvenlik statik analizi |
| pip-audit | 2.10.1 | Bağımlılık açığı taraması |

## Özet Sonuçlar

| Metrik | Sonuç | Durum |
| --- | --- | --- |
| Test sayısı | **371 geçti, 0 başarısız** | ✅ |
| İş katmanı kapsamı (`app/ui` hariç) | **%100** (1.631 satır) — CI eşiği %98 | ✅ |
| Arayüz kapsamı (`app/ui`, GUI testleri) | **%81** (2.578 / 3.168 satır) | ✅ |
| flake8 | **0 uyarı** | ✅ |
| pylint | **10.00 / 10** | ✅ |
| bandit | **0 bulgu** | ✅ |
| pip-audit | 1 yeni bildirim: Pillow CVE-2026-137940 (22.12.2026, orta; düzeltilmiş sürüm henüz yok); uygulama kodu Pillow'u doğrudan kullanmaz | ⚠️ |
| Maksimum satır uzunluğu / karmaşıklık | 100 karakter / 12 | ✅ |

## Kapsam Detayı

```powershell
python -m pytest --cov=app --cov-report=term-missing
python -m pytest --cov=app/ui --cov-config=.coveragerc-ui
```

İş katmanındaki tüm dosyalar (`database.py`, `grading.py`, `validators.py`, `models.py`,
`demo_data.py` ve `app/services/*` altındaki 10 servis) **%100** kapsanır.

| Arayüz dosyası | Kapsam |
| --- | --- |
| `login.py` | %96 |
| `student_portal.py` | %95 |
| `enrollments_tab.py` | %93 |
| `theme.py` | %92 |
| `app_window.py` | %87 |
| `common.py` | %86 |
| `dashboard.py`, `students_tab.py` | %85 |
| `courses_tab.py` | %82 |
| `messages.py` | %79 |
| `attendance_tab.py`, `departments_tab.py` | %78 |
| `grades_tab.py` | %76 |
| `reports_tab.py` | %71 |
| `dialogs.py` | %68 |
| `forms.py` | %55 |
| **Toplam** | **%81** |

### Arayüz testleri nasıl çalışır?

GUI testleri (`tests/test_gui.py`, `gui` işaretli) gerçek bir Tk penceresi açar. CI'da
Linux üzerinde `xvfb-run` sanal ekranı, Windows'ta runner'ın masaüstü oturumu kullanılır.
Ekran yoksa modül otomatik atlanır. Arayüz kapsamı `.coveragerc-ui` ile ayrı raporlanır.

## flake8 Yapılandırması

`.flake8`:

```ini
[flake8]
max-line-length = 100
max-complexity = 12
per-file-ignores =
    tests/*:E501
```

Kodda `# noqa` kullanılmamıştır; tüm uyarılar gerçek düzeltmelerle giderilmiştir.

## pylint Yapılandırması

`.pylintrc` içinde yalnızca projeye uygun, gürültü üreten kontroller kapatıldı:

- `missing-*-docstring` — her iç fonksiyon için docstring zorunluluğu kaldırıldı.
- `too-few-public-methods` — veri modeli sınıfları için.
- `duplicate-code` — benzer CRUD blokları servisler arasında bilinçli olarak ayrık tutuldu.
- `fixme` — yol haritası notları.

Tasarım limitleri (`.pylintrc`):

```ini
[DESIGN]
max-args = 8
max-attributes = 25
max-locals = 20
max-parents = 10
max-positional-arguments = 8
```

## Test Dağılımı

| Test dosyası | Test | Kapsam |
| --- | --- | --- |
| `test_boundaries.py` | 84 | Sınır değerler, parola politikası |
| `test_grading.py` | 30 | Ortalama, harf sınırları, GNO |
| `test_attendance.py` | 29 | Yoklama, 4/5 hafta sınırı, DZ |
| `test_grades.py` | 28 | Not CRUD, karne, sınıf özeti |
| `test_security.py` | 27 | SQL/formül enjeksiyonu, PBKDF2, yetki |
| `test_auth.py` | 21 | Kurulum, giriş, şifre |
| `test_students.py`, `test_courses.py` | 18 + 18 | CRUD, arama, doğrulama |
| `test_demo_data.py` | 16 | Demo veritabanı |
| `test_semesters.py` | 13 | Dönem kapanışı, tetikleyiciler |
| `test_gui.py` | 19 | Otomatik arayüz testleri |
| `test_registrar.py` | 15 | Öğrenci İşleri, bölümler, şema sürüm 5 |
| `test_messages.py` | 10 | Mesajlaşma, ders kaydı |
| `test_reports.py`, `test_grade_sheet.py` | 9 + 9 | PDF/CSV, toplu not |
| `test_login_view.py` | 2 | Giriş ekranı: elle giriş, hesap listesi göstermez |
| `test_database.py`, `test_migration.py`, `test_excel_export.py` | 6 + 5 + 5 | Şema, geçiş, Excel |
| `test_teacher_scope.py` | 3 | Öğretmenin yalnızca kendi derslerini görmesi |
| `test_integration.py`, `test_performance.py` | 3 + 1 | Uçtan uca, performans |
| **Toplam** | **371** | |

## CI Kapısı

`.github/workflows/ci.yml` her `push` ve `pull_request` olayında iki iş çalıştırır:

- **test** — Ubuntu + Windows × Python 3.11 / 3.12 / 3.13 matrisinde tüm testler,
  `--cov-fail-under=98` eşiğiyle; Linux'ta GUI testleri `xvfb-run` altında.
- **quality** — `flake8`, `pylint`, `bandit -r app main.py`,
  `pip-audit -r requirements.txt -r requirements-dev.txt`.

Adımlardan biri başarısız olursa iş akışı kırmızı olur. Güvenlik ve performans ayrıntıları
[`guvenlik_performans_uat.md`](guvenlik_performans_uat.md) dosyasındadır.
