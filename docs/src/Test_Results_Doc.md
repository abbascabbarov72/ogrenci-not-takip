# 1. Giriş

## 1.1 Amaç

Bu doküman, Öğrenci Not Takip Sistemi'nin (ONTS) test stratejisini, test ortamını, yürütülen testleri, elde edilen sonuçları ve bulunan hataları kayıt altına alır. Amaç; yazılımın gereksinimleri karşıladığını göstermek, kalan riskleri görünür kılmak ve teslim edilen prototipin güvenilirlik düzeyini ortaya koymaktır.

Doküman; her test grubunu bir gereksinimle, her hata kaydını bir düzeltmeyle ve her metriği bir komutla ilişkilendirir.

## 1.2 Kapsam

| Kapsam içi | Kapsam dışı |
| --- | --- |
| `app/database.py`, `models.py`, `grading.py`, `validators.py` | Üçüncü taraf kütüphanelerin iç testleri |
| `app/services/*` (öğrenci, ders, not, rapor, hesap, kayıt, mesaj, dönem, devamsızlık, Excel) | İşletim sistemi ve donanım testleri |
| `app/demo_data.py`, şema geçişleri (sürüm 1→5) | Stres testi (10.000+ öğrenci) |
| `app/ui/*` otomatik GUI testleri (Tkinter, xvfb) | Ağ sızma testi (uygulama ağ kullanmaz) |
| Güvenlik testleri (SQL enjeksiyonu, parola, yetki, formül enjeksiyonu) | Yazıcı/Donanım uyumluluğu |
| Performans ölçümü (1.000 / 5.000 öğrenci) | Gerçek kullanıcılarla UAT (ekip tarafından yapılacak, bkz. HK-07) |
| PDF/CSV/Excel çıktı üretimi | |

## 1.3 Test Yaklaşımı

Test piramidinin üç katmanı kullanılmıştır:

1. **Birim testleri:** Saf hesaplama (`grading.py`), doğrulama (`validators.py`) ve model davranışları. Hızlı, izole, dış bağımlılık yok.
2. **Entegrasyon testleri:** Servisler + gerçek SQLite (geçici dosya). CRUD, transaction, cascade, rapor üretimi.
3. **Sistem / GUI testleri:** Gerçek Tkinter penceresinde giriş, öğretmen paneli, dönem kilidi, devamsızlık ekranı ve öğrenci portalının otomatik olarak gezilmesi (`test_gui.py`, `test_login_view.py`); uçtan uca senaryolar (`test_integration.py`).
4. **Sınır değer ve güvenlik testleri:** Tüm sayısal ve metin alanlarının alt/üst sınırları (`test_boundaries.py`), güvenlik kontrolleri (`test_security.py`).
5. **Performans ölçümü:** `tools/benchmark.py` ve `test_performance.py` (300 öğrencilik duman ölçümü, `slow` işaretli).

Buna ek olarak **statik analiz** (flake8, pylint), **güvenlik taraması** (bandit, pip-audit) ve **CI kalite kapısı** uygulanır. Testler " Arrange–Act–Assert" düzenine ve açıklayıcı isimlendirmeye uyar; her test bağımsız geçici veritabanı kullanır.

# 2. Test Ortamı

## 2.1 Donanım ve Yazılım

| Öğe | Değer |
| --- | --- |
| İşletim sistemi | Windows 11 Pro, 64-bit (yerel); CI: Ubuntu + Windows |
| Python | 3.12.10 (yerel); CI: 3.11, 3.12, 3.13 |
| pytest / pytest-cov / coverage | 9.2.0 / 7.1.0 / 7.17.0 |
| flake8 | 7.5.0 |
| pylint | 4.1.3 |
| bandit / pip-audit | 1.9.4 / 2.10.1 |
| fpdf2 / openpyxl | 2.8.9 / 3.1.5 |
| SQLite | Python `sqlite3` modülü (yerel) |
| Test tarihi | 20.12.2026 |

## 2.2 Test Verisi

- Her test `tmp_path` altında yeni bir SQLite dosyası oluşturur; testler arası veri paylaşımı yoktur.
- Ortak `sample` fixture'ı bir öğrenci, iki ders ve üç not üretir.
- Demo veri testi 4 öğretmen, 8 ders, 30 öğrenci, notlar, mesajlar ve 10 haftalık yoklama yükler.
- Güvenlik ve sınır testleri kötü niyetli girdiler (`' OR 1=1 --`, `=HYPERLINK(...)`) ve sınır değerler (0, 100, 100.01, 14. hafta, 15. hafta) kullanır.
- Tarih içeren testlerde sabit tarih (`2026-10-01`, `2026-11-01`) kullanılır; sistem saatine bağımlılık en aza indirilir.

## 2.3 Çalıştırma Komutları

```powershell
# Tüm testler
python -m pytest -q

# Kapsam ile
python -m pytest --cov=app --cov-report=term-missing

# GUI testleri ve arayüz kapsamı
python -m pytest tests/test_gui.py --cov=app/ui --cov-config=.coveragerc-ui

# Statik analiz ve güvenlik
python -m flake8 app tests main.py tools
python -m pylint app main.py
python -m bandit -r app main.py -q
python -m pip_audit -r requirements.txt -r requirements-dev.txt
```

# 3. Test Özeti

## 3.1 Genel Sonuç

| Metrik | Sonuç | Hedef | Durum |
| --- | --- | --- | --- |
| Toplanan test | 371 | ≥ 300 | Karşılandı |
| Geçen test | 371 | Tümü | Karşılandı |
| Başarısız test | 0 | 0 | Karşılandı |
| Atlanan test | 0 | - | Bilgi |
| Toplam süre | ≈ 162 s (GUI testleri dahil) | < 5 dk | Karşılandı |
| İş katmanı kapsamı (`app/ui` hariç) | %100 (1.631/1.631 satır) | ≥ %98 (CI eşiği) | Karşılandı |
| Arayüz katmanı kapsamı | %81 (2.578/3.168 satır) | Raporlanır | Bilgi |
| flake8 uyarısı | 0 | 0 | Karşılandı |
| pylint puanı | 10.00 / 10 | ≥ 9.00 | Karşılandı |
| bandit bulgusu | 0 | 0 | Karşılandı |
| pip-audit açığı | 1 açık: Pillow CVE-2026-137940 (düzeltilmiş sürüm bekleniyor) | 0 | Takipte |

## 3.2 Test Dağılımı

| Test dosyası | Test sayısı | Odak |
| --- | --- | --- |
| `tests/test_boundaries.py` | 84 | Tüm alanların sınır değerleri, parola politikası, kayıt kuralları |
| `tests/test_grading.py` | 30 | Ağırlıklı ortalama, harf sınırları, katsayı, GNO |
| `tests/test_attendance.py` | 29 | Yoklama, 4/5 hafta sınırı, DZ, kapalı dönem, Excel listesi |
| `tests/test_grades.py` | 28 | Not CRUD, varsayılan ağırlık, karne, sınıf özeti |
| `tests/test_security.py` | 27 | SQL enjeksiyonu, PBKDF2, kullanıcı adı sızıntısı, yetki, formül enjeksiyonu |
| `tests/test_auth.py` | 21 | İlk kurulum, giriş, öğrenci hesabı, şifre değiştirme |
| `tests/test_students.py` | 18 | Öğrenci CRUD, arama, benzersizlik |
| `tests/test_courses.py` | 18 | Ders CRUD, kod normalizasyonu, kredi |
| `tests/test_demo_data.py` | 16 | Demo veritabanı, idempotentlik, gerçek veriyi koruma |
| `tests/test_semesters.py` | 13 | Dönem listesi, kapatma/açma, tetikleyiciler, ders taşıma |
| `tests/test_gui.py` | 19 | Giriş, rol seçimi, öğretmen ve Öğrenci İşleri sekmeleri, dönem kilidi, devamsızlık, portal |
| `tests/test_registrar.py` | 15 | Şema sürüm 5 geçişi, bölüm tanımları, Öğrenci İşleri hesabı, rol uyuşmazlığı |
| `tests/test_messages.py` | 10 | Mesaj hedefleri, okunmamış sayısı, ders kaydı |
| `tests/test_reports.py` | 9 | CSV, PDF, önizleme |
| `tests/test_grade_sheet.py` | 9 | Toplu not girişi, tek işlem |
| `tests/test_login_view.py` | 2 | Giriş ekranı: elle giriş, hesap listesi göstermez |
| `tests/test_database.py` | 6 | Şema, FK, cascade, rollback |
| `tests/test_excel_export.py` | 5 | xlsx sayfaları, Türkçe karakter, başlıklar |
| `tests/test_migration.py` | 5 | Sürüm 1 veritabanının taşınması, otomatik yedek, geri alma |
| `tests/test_teacher_scope.py` | 3 | Öğretmenin yalnızca kendi ders, öğrenci ve raporlarını görmesi |
| `tests/test_integration.py` | 3 | Uçtan uca: not → devamsızlık → dönem kapanışı → Excel, Türkçe yol |
| `tests/test_performance.py` | 1 | 300 öğrencide rapor süreleri (`slow`) |
| **Toplam** | **371** | - |

## 3.3 Kapsam Detayı

```text
Name                                 Stmts   Miss  Cover   Missing
------------------------------------------------------------------
app\__init__.py                          2      0   100%
app\config.py                           18      0   100%
app\database.py                         97      0   100%
app\demo_data.py                       185      0   100%
app\errors.py                            7      0   100%
app\grading.py                          41      0   100%
app\models.py                          162      0   100%
app\services\__init__.py                11      0   100%
app\services\attendance_service.py      69      0   100%
app\services\auth_service.py           108      0   100%
app\services\course_service.py          74      0   100%
app\services\department_service.py      47      0   100%
app\services\enrollment_service.py      34      0   100%
app\services\excel_export.py            46      0   100%
app\services\grade_service.py          206      0   100%
app\services\message_service.py         96      0   100%
app\services\report_service.py         237      0   100%
app\services\semester_service.py        42      0   100%
app\services\student_service.py         64      0   100%
app\validators.py                       85      0   100%
------------------------------------------------------------------
TOTAL                                 1631      0   100%
```

v1'de kapsam dışı kalan satırlar (font yedeği, güncelleme çakışmaları, uzunluk aşımı) `test_boundaries.py` ile kapatılmıştır. `GradeService.delete` içindeki ulaşılamayan dal kaldırılmış (HK-03); `student_report` içinde mantıksal olarak ulaşılamayan tek satır `# pragma: no cover` ile işaretlenmiştir.

**Arayüz kapsamı (%81):** En yüksek `login.py` (%96) ve `student_portal.py` (%95); en düşük `forms.py` (%55) ve `dialogs.py` (%68). Kalan satırlar çoğunlukla hata kutusu ve dosya kaydetme diyaloğu dallarıdır; bu dallar servis katmanında zaten test edilmektedir.

# 4. Test Yürütme Detayları

## 4.1 Birim Testleri – Hesaplama (`test_grading.py`)

| TC | Senaryo | Girdi / koşul | Beklenen | Gerçek | Durum |
| --- | --- | --- | --- | --- | --- |
| TC-GRD-01 | Temel ağırlıklı ortalama | (80,40), (60,60) | 68.00 | 68.00 | Geçti |
| TC-GRD-02 | Ağırlık normalizasyonu | (100,1), (50,1) | 75.00 | 75.00 | Geçti |
| TC-GRD-03 | Sıfır ağırlık | (100,0) | `None` | `None` | Geçti |
| TC-GRD-04 | Boş liste | `[]` | `None` | `None` | Geçti |
| TC-GRD-05 | Harf sınırları (13 parametre) | 0 – 100 arası eşikler | AA…FF | AA…FF | Geçti |
| TC-GRD-06 | Katsayılar (9 parametre) | 40 – 95 | 0.0 – 4.0 | 0.0 – 4.0 | Geçti |
| TC-GRD-07 | Geçme eşiği | 60 ve 59.99 | True / False | True / False | Geçti |
| TC-GRD-08 | Kredi ağırlıklı GNO | (4.0,4), (2.0,4) | 3.00 | 3.00 | Geçti |
| TC-GRD-09 | Kredisiz GNO | `[]`, (4.0,0) | `None` | `None` | Geçti |
| TC-GRD-10 | Puan biçimlendirme | 68.0, 3.5, `None` | "68.00", "3.5", "-" | Aynı | Geçti |

**Toplam:** 30 test (parametrik genişleme dahil).

## 4.2 Birim / Entegrasyon – Veritabanı (`test_database.py`)

| TC | Senaryo | Koşul | Beklenen | Gerçek | Durum |
| --- | --- | --- | --- | --- | --- |
| TC-DB-01 | Şema oluşturma | Yeni DB | `students`, `courses`, `grades` var | Var | Geçti |
| TC-DB-02 | Bellek içi DB | `:memory:` | Sorgu çalışır | Çalıştı | Geçti |
| TC-DB-03 | Yabancı anahtar | `PRAGMA foreign_keys` | 1 | 1 | Geçti |
| TC-DB-04 | Öğrenci cascade | Öğrenci sil | İlgili notlar silinir | Silindi | Geçti |
| TC-DB-05 | Ders cascade | Ders sil | O derse ait notlar silinir | Silindi | Geçti |
| TC-DB-06 | Transaction rollback | Hata fırlat | Kayıt eklenmez | Eklenmedi | Geçti |

## 4.3 Entegrasyon – Öğrenci (`test_students.py`)

| TC | Senaryo | Girdi / koşul | Beklenen | Gerçek | Durum |
| --- | --- | --- | --- | --- | --- |
| TC-STU-01 | Ekleme ve getirme | Geçerli öğrenci | Kayıt oluşur, `full_name`/`label` doğru | Doğru | Geçti |
| TC-STU-02 | Boşluk temizleme | `" 2026009 "` | `"2026009"` | `"2026009"` | Geçti |
| TC-STU-03 | Benzersiz numara | Aynı numara | `ValidationError` | Hata | Geçti |
| TC-STU-04 | Zorunlu alanlar | Boş no/ad/soyad | `ValidationError` | Hata | Geçti |
| TC-STU-05 | Geçersiz numara (4) | `12`, boşluklu, `!`, 21 karakter | `ValidationError` | Hata | Geçti |
| TC-STU-06 | Geçersiz e-posta (4) | `elif`, `elif@`, `elif@okul`, `@okul.edu.tr` | `ValidationError` | Hata | Geçti |
| TC-STU-07 | Güncelleme | Yeni ad/soyad/bölüm | Alanlar değişir | Değişti | Geçti |
| TC-STU-08 | Güncellemede çakışma | Var olan numara | `ValidationError` | Hata | Geçti |
| TC-STU-09 | Olmayan kaydı güncelleme | id=999 | `NotFoundError` | Hata | Geçti |
| TC-STU-10 | Silme | Mevcut kayıt | Silinir; tekrar silme hata verir | Doğru | Geçti |
| TC-STU-11 | Listeleme ve arama | Ad, bölüm, e-posta | Doğru filtre | Doğru | Geçti |
| TC-STU-12 | Sayım | 0 → 1 kayıt | 0 → 1 | 0 → 1 | Geçti |

**Toplam:** 18 test.

## 4.4 Entegrasyon – Ders (`test_courses.py`)

| TC | Senaryo | Girdi / koşul | Beklenen | Gerçek | Durum |
| --- | --- | --- | --- | --- | --- |
| TC-CRS-01 | Kod normalizasyonu | `bil101` | `BIL101` | `BIL101` | Geçti |
| TC-CRS-02 | Varsayılan kredi | Kredi verilmez | 3 | 3 | Geçti |
| TC-CRS-03 | Büyük/küçük harf tekilliği | `BIL101` + `bil101` | `ValidationError` | Hata | Geçti |
| TC-CRS-04 | Geçersiz kredi (6) | 0, 11, -3, `abc`, 3.5, boş | `ValidationError` | Hata | Geçti |
| TC-CRS-05 | Geçersiz kod (4) | boş, `A`, boşluklu, `@` | `ValidationError` | Hata | Geçti |
| TC-CRS-06 | Boş ders adı | `"  "` | `ValidationError` | Hata | Geçti |
| TC-CRS-07 | Güncelleme | Kod/ad/kredi/dönem | Alanlar değişir | Değişti | Geçti |
| TC-CRS-08 | Olmayan dersi güncelleme | id=42 | `NotFoundError` | Hata | Geçti |
| TC-CRS-09 | Silme | Mevcut ders | Silinir; tekrar silme hata verir | Doğru | Geçti |
| TC-CRS-10 | Arama | `matematik`, `Kaya`, `hukuk` | Doğru sonuç/boş | Doğru | Geçti |

**Toplam:** 18 test.

## 4.5 Entegrasyon – Not ve Karne (`test_grades.py`)

| TC | Senaryo | Girdi / koşul | Beklenen | Gerçek | Durum |
| --- | --- | --- | --- | --- | --- |
| TC-GR-01 | Varsayılan ağırlık | Final, puan 70 | Ağırlık 60, tarih atanır | 60 | Geçti |
| TC-GR-02 | Virgüllü ondalık | `"78,5"`, `01.11.2026` | 78.5, 2026-11-01 | Doğru | Geçti |
| TC-GR-03 | Aynı sınav türü | Mevcut Vize | `ValidationError` | Hata | Geçti |
| TC-GR-04 | Geçersiz tür (3) | `Quiz`, boş, `vize` | `ValidationError` | Hata | Geçti |
| TC-GR-05 | Geçersiz puan (4) | -1, 101, `abc`, boş | `ValidationError` | Hata | Geçti |
| TC-GR-06 | Geçersiz ağırlık (3) | 0, 150, `ağır` | `ValidationError` | Hata | Geçti |
| TC-GR-07 | Geçersiz tarih | `2026-13-40` | `ValidationError` | Hata | Geçti |
| TC-GR-08 | Olmayan öğrenci/ders | id=999 | `NotFoundError` | Hata | Geçti |
| TC-GR-09 | Karne ortalamaları | 2 ders, 3 not | BIL 68.00/DC, MAT 90.00/AA, GNO 2.75 | Doğru | Geçti |
| TC-GR-10 | Kalan ders | Final 45 | FF, "Kaldı" | Doğru | Geçti |
| TC-GR-11 | Notsuz öğrenci | Not yok | Boş liste, GNO `None`, "Not yok" | Doğru | Geçti |
| TC-GR-12 | Olmayan öğrenci karnesi | id=999 | `NotFoundError` | Hata | Geçti |
| TC-GR-13 | Güncelleme ortalamayı değiştirir | Final 60 → 100 | 92.00 / AA | Doğru | Geçti |
| TC-GR-14 | Öğrenci/ders listeleri | 3 not | Sıra ve puanlar doğru | Doğru | Geçti |
| TC-GR-15 | Not silme | İlk not | Silinir, sayı 2 olur | Doğru | Geçti |
| TC-GR-16 | Sınıf özeti | 2 öğrenci | GNO 4.0/0.0, durum Geçti/Kaldı | Doğru | Geçti |

**Toplam:** 23 test.

## 4.6 Entegrasyon – Rapor (`test_reports.py`)

| TC | Senaryo | Girdi / koşul | Beklenen | Gerçek | Durum |
| --- | --- | --- | --- | --- | --- |
| TC-RPT-01 | Öğrenci CSV | Örnek veri | Başlıklar, BIL101 68.00/DC, MAT101 AA | Doğru | Geçti |
| TC-RPT-02 | Sınıf CSV | Örnek veri | GNO 2.75, durum Geçti | Doğru | Geçti |
| TC-RPT-03 | Öğrenci PDF | Örnek veri | `%PDF` ile başlar, > 1000 bayt | Doğru | Geçti |
| TC-RPT-04 | Sınıf PDF | Örnek veri | `%PDF` ile başlar, > 1000 bayt | Doğru | Geçti |
| TC-RPT-05 | Eksik klasör | `alt/klasor/karne.pdf` | Klasörler oluşur, dosya yazılır | Doğru | Geçti |
| TC-RPT-06 | Boş sınıf | Kayıt yok | Geçerli PDF, tek satır CSV | Doğru | Geçti |
| TC-RPT-07 | Önizlemeler | Örnek veri | "Elif Yılmaz", "BIL101", "GNO: 2.75" | Doğru | Geçti |
| TC-RPT-08 | Servis bağımlılığı | Enjekte edilen servisler | Aynı nesneler kullanılır | Doğru | Geçti |

## 4.7 Demo Veri (`test_demo_data.py`)

| TC | Senaryo | Beklenen | Gerçek | Durum |
| --- | --- | --- | --- | --- |
| TC-DEMO-01 | Demo yükleme | 51 yeni kayıt, 6 öğrenci | 51 / 6 | Geçti |
| TC-DEMO-02 | Idempotentlik | İkinci çalıştırma 0 ekler | 0 | Geçti |
| TC-DEMO-03 | Rapor üretilebilirliği | 6 özet, Geçti ve Kaldı birlikte | Doğru | Geçti |

## 4.8 Arayüz Duman Testi (Manuel, v1)

Otomatik UI testi CI'da çalıştırılmaz (görüntü sunucusu yok). Bunun yerine aşağıdaki manuel duman testi uygulanmıştır:

| # | Adım | Beklenen | Sonuç |
| --- | --- | --- | --- |
| UI-01 | `python main.py --demo` ile aç | Giriş ekranı ve rol kartları görünür | Geçti |
| UI-02 | Öğretmen rolüyle giriş yap | Üst gezinmeli öğretmen paneli açılır | Geçti |
| UI-03 | Altı öğretmen ekranını gez | Tüm ekranlar çökmeden yüklenir | Geçti |
| UI-04 | Öğrenci rolüne geç | Sol kenar çubuklu portal açılır | Geçti |
| UI-05 | Altı öğrenci ekranını gez | Tüm ekranlar çökmeden yüklenir | Geçti |
| UI-06 | Öğrenci listesinde arama yap | Liste filtrelenir, sayaç güncellenir | Geçti |
| UI-07 | Notlar ekranında öğrenci seç | Not listesi ve GNO kartı güncellenir | Geçti |
| UI-08 | Raporlar ekranında önizleme | Karne/sınıf özeti metni görünür | Geçti |
| UI-09 | Boş veritabanıyla aç | Listeler boş, çökme yok | Geçti |
| UI-10 | Demo veri yükle | 51 kayıt eklenir, liste yenilenir | Geçti |
| UI-11 | Pencereyi kapat | Bağlantı kapanır, hata yok | Geçti |

Ekran görüntüleri: `docs/ekran-giris.png`, `docs/ekran-ogretmen-ana.png`,
`docs/ekran-ogrenciler.png`, `docs/ekran-dersler.png`, `docs/ekran-notlar.png`,
`docs/ekran-raporlar.png`, `docs/ekran-not-dokumu.png`, `docs/ekran-mesajlar.png`,
`docs/ekran-ogrenci-ana.png`, `docs/ekran-ogrenci-dersler.png`,
`docs/ekran-ogrenci-notlar.png`, `docs/ekran-ogrenci-ortalama.png`,
`docs/ekran-ogrenci-ofis.png`, `docs/ekran-ogrenci-mesajlar.png`.

Aşağıdaki görüntüler duman testi sırasında, demo veri yüklüyken alınmıştır.

![Giriş ve rol seçimi](../ekran-giris.png)
<p class="caption">Şekil 4.1 — UI-01: Giriş ekranı ve rol kartları</p>

![Öğretmen ana sayfası](../ekran-ogretmen-ana.png)
<p class="caption">Şekil 4.2 — UI-02/UI-03: Öğretmen paneli ve özet kartları</p>

![Öğrenciler ekranı](../ekran-ogrenciler.png)
<p class="caption">Şekil 4.3 — UI-06: Öğrenciler ekranı ve arama</p>

![Notlar ekranı](../ekran-notlar.png)
<p class="caption">Şekil 4.4 — UI-07: Notlar ekranı, not listesi ve GNO kartı</p>

![Raporlar ekranı](../ekran-raporlar.png)
<p class="caption">Şekil 4.5 — UI-08: Raporlar ekranında sınıf özeti önizlemesi</p>

![Öğrenci ana sayfası](../ekran-ogrenci-ana.png)
<p class="caption">Şekil 4.6 — UI-04/UI-05: Öğrenci portalı ve karne özeti</p>

![Öğrenci ofis saatleri](../ekran-ogrenci-ofis.png)
<p class="caption">Şekil 4.7 — UI-05: Öğrenci ofis saatleri ekranı</p>

## 4.9 Statik Analiz

### flake8

```text
python -m flake8 app tests main.py
(çıktı yok)
```

**Sonuç:** 0 uyarı. Yapılandırma: satır ≤ 100, karmaşıklık ≤ 12, test dosyalarında `E501` istisnası.

### pylint

```text
python -m pylint app main.py
Your code has been rated at 10.00/10
```

**Sonuç:** 10.00 / 10. Devre dışı bırakılan kontroller ve gerekçeleri Coding Standards dokümanında listelenmiştir.

## 4.10 CI Yürütmesi

`.github/workflows/ci.yml` her `push` (main) ve `pull_request` olayında iki iş çalıştırır:

**test** (matris: Ubuntu + Windows × Python 3.11 / 3.12 / 3.13 = 6 kombinasyon)

1. Depoyu çek, Python'u kur (pip cache),
2. `requirements-dev.txt` ile bağımlılıkları kur,
3. Linux'ta `xvfb-run` ile, Windows'ta doğrudan tüm testler + `--cov-fail-under=98`,
4. Linux / 3.12'de arayüz kapsamı ayrıca raporlanır.

**quality**

1. `flake8 app tests main.py tools`,
2. `pylint app main.py`,
3. `bandit -r app main.py`,
4. `pip-audit -r requirements.txt -r requirements-dev.txt`.

Adımlardan biri başarısız olursa iş akışı kırmızı olur. README'deki CI rozeti son durumu gösterir.

## 4.11 Yürütme ve Kapsam Çıktıları

Aşağıdaki görüntüler sürüm 2.1'in tam yürütmesinden (Windows, Python 3.12) üretilmiştir; ham çıktı `docs/src/pytest_output.txt` dosyasındadır.

![pytest çıktısı](../test-pytest.png)
<p class="caption">Şekil 4.5 — pytest yürütmesi: 371 test, 0 başarısız, 162,17 s</p>

![Kapsam tablosu](../test-kapsam.png)
<p class="caption">Şekil 4.6 — Modül bazında kapsam: toplam %100 (1.631/1.631 satır, app/ui hariç)</p>

## 4.12 Sürüm 2.0 / 2.1 Test Grupları

| Grup | Dosya | Örnek test senaryoları | Sonuç |
| --- | --- | --- | --- |
| Dönem kapanışı | `test_semesters.py` | Kapalı dönemde not ekleme/güncelleme/silme reddi; doğrudan SQL'de tetikleyici `DONEM_KAPALI`; yeniden açınca düzenleme; kapalı dersi taşıma reddi; raporlar çalışmaya devam eder | 13/13 geçti |
| Devamsızlık | `test_attendance.py` | 4 hafta → geçer, 5 hafta → DZ; hafta 0 ve 15 reddi; kayıtsız öğrenci reddi; UPSERT; DZ'nin GNO'ya etkisi; kapalı dönemde yoklama reddi | 29/29 geçti |
| Excel | `test_excel_export.py` | Karne, sınıf (iki sayfa), devamsızlık listesi; Türkçe karakter; başlık satırı | 5/5 geçti |
| Sınır değer | `test_boundaries.py` | Puan -0.01 / 0 / 100 / 100.01; kredi 0/1/10/11; öğrenci no 2/3/20/21 karakter; parola 7/8 karakter | 84/84 geçti |
| Güvenlik | `test_security.py` | `' OR 1=1 --` aramaları; parola özetinin düz metin içermemesi; aynı parolaya farklı tuz; bilinmeyen kullanıcıda aynı mesaj; başkasının mesajını açamama; `=`/`+`/`-`/`@` hücre kaçışı | 27/27 geçti |
| GUI | `test_gui.py` | İlk kurulum → öğretmen paneli; hatalı giriş mesajı; sekmeler arası gezinme; dönem kilidi düğmesi; devamsızlık ekranında Gelmedi işaretleyip kaydetme; öğrenci portalında devamsızlık sütunu; Öğrenci İşleri ekranları; öğretmenin yalnızca kendi ders ve öğrencilerini görmesi | 19/19 geçti |
| Uçtan uca | `test_integration.py` | Not girişi → yoklama → DZ → dönem kapanışı → Excel; boşluk ve Türkçe karakter içeren klasörde çalışma | 3/3 geçti |
| Performans | `test_performance.py`, `tools/benchmark.py` | 300 öğrencide sınıf raporları < 3 sn; 1.000 öğrencide PDF 0,65 sn, Excel 1,09 sn | Geçti |

Ayrıntılı güvenlik kontrol listesi (GK-01…GK-11), performans tabloları ve UAT senaryoları `docs/guvenlik_performans_uat.md` dosyasındadır.

# 5. Test Sonuçları ve Bulgular

## 5.1 Genel Değerlendirme

- 371 testin tamamı **geçmiştir**; başarısız test yoktur.
- İş katmanı kapsamı **%100**'dür; CI eşiği %98'dir.
- Arayüz katmanı otomatik GUI testleriyle %81 kapsanmıştır.
- Statik analizde **sıfır flake8 uyarısı**, **10.00 pylint puanı**, **sıfır bandit bulgusu** ve **sıfır bilinen bağımlılık açığı** elde edilmiştir.
- Dönem kapanışı hem servis hem veritabanı düzeyinde, devamsızlık sınırı 4/5 hafta sınırında doğrulanmıştır.

## 5.2 Hata Kayıtları (Defect Log)

| ID | Başlık | Önem | Tespit | Açıklama | Düzeltme | Durum |
| --- | --- | --- | --- | --- | --- | --- |
| D-01 | Tarih hata mesajı uyuşmazlığı | Düşük | Birim testi | Test `"Tarih"` metnini arıyordu; servis `"Sınav tarihi ..."` mesajı üretiyordu. | Test beklentisi servis mesajıyla hizalandı (`"tarihi"`). | Kapalı |
| D-02 | Kullanılmayan importlar | Düşük | flake8 F401 | `reports_tab.py` içinde kullanılmayan importlar vardı. | İlgili importlar kaldırıldı. | Kapalı |
| D-03 | Devam satırı girintisi | Düşük | flake8 E128 | `tests/test_reports.py` içinde çok satırlı çağrıda hizalama hatası. | Girinti PEP 8'e uygun düzeltildi. | Kapalı |
| D-04 | Geçersiz pylint seçenekleri | Düşük | pylint uyarısı | `.pylintrc` içinde `suggestion-mode` ve `max-ancestors` tanınmıyordu. | Geçersiz/eskimiş seçenekler kaldırıldı, `max-parents` kullanıldı. | Kapalı |

**Sürüm 2.1 çalışmasında bulunanlar**

| ID | Başlık | Önem | Tespit | Düzeltme | Durum |
| --- | --- | --- | --- | --- | --- |
| HK-01 | `teacher_stats` sorguları f-string ile kuruluyordu | Düşük | bandit B608 | Sabit sorgu metinleri | Kapalı |
| HK-02 | Klasör açma komutu kısmi yolla çağrılıyordu | Düşük | bandit B607 | `shutil.which` ile tam yol | Kapalı |
| HK-03 | `GradeService.delete` içinde ulaşılamayan dal | Düşük | Kapsam raporu | Dal kaldırıldı | Kapalı |
| HK-04 | Klavye odağı kontrolü xvfb'de başarısız olabilir | Düşük | CI hazırlığı | Odak yoksa kontrol atlanır | Kapalı |
| HK-05 | `test_ui_changes_survive_full_restart` bir kez Tk hatasıyla düştü | Düşük | Yerel test | Sonraki 6+ çalıştırmada tekrarlanmadı | İzleniyor |
| HK-06 | Excel sınıf raporu karneyi iki kez hesaplıyor | Düşük | Performans ölçümü | 5.000 öğrencide < 6 sn, ertelendi | Ertelendi |
| HK-07 | Gerçek kullanıcılarla UAT yapılmadı | Orta | Kabul kriteri | Ekip tarafından yapılacak | Açık |
| HK-08 | CI'da Python 3.12'de `list()` metodu yerleşik `list` tipini gölgeliyor, testler içe aktarılamıyordu (#19) | Yüksek | İlk CI çalıştırması | `from __future__ import annotations`; CI matrisine 3.11 eklendi | Kapalı |

**Hata özeti:** 12 kayıt; 10'u kapatılmış, 1'i izleniyor (HK-05), 1'i açık (HK-07, süreç maddesi). İşlevsel davranışı etkileyen açık hata yoktur.

## 5.3 Riskler ve Sınırlamalar

| ID | Risk | Etki | Olasılık | Azaltma / not |
| --- | --- | --- | --- | --- |
| R-01 | Arayüzün bir kısmı otomatik test dışında (%21) | Düşük | Orta | GUI testleri + servis katmanında %100 kapsam |
| R-02 | PDF Türkçe fontu sisteme bağlı | Düşük | Düşük | Arial → Segoe UI → DejaVu → Liberation → latin-1 fallback |
| R-03 | SQLite tek yazıcı | Düşük | Düşük | Tek bilgisayar kullanımı; kısa transaction; yedekleme |
| R-04 | `LIKE '%...%'` büyük veride yavaş | Düşük | Orta | Küçük ölçek; ileride FTS5 |
| R-05 | Tarih/saat sistem saatine bağlı | Düşük | Düşük | Testlerde sabit tarih; varsayılan bugün |
| R-06 | Kullanıcı hatasıyla veri kaybı | Orta | Düşük | Silme onayı + yedekleme |
| R-07 | Python sürüm farkları | Düşük | Düşük | CI 3.11/3.12/3.13 × Windows/Linux matrisi |
| R-08 | Gerçek kullanıcı geri bildirimi yok | Orta | Orta | UAT senaryoları hazır (HK-07) |

## 5.4 Gereksinim Kapsama Durumu

| Gereksinim grubu | İlgili testler | Durum |
| --- | --- | --- |
| FR-01 – FR-08 Öğrenci | TC-STU-01…12, TC-DB-04 | Tam |
| FR-09 – FR-16 Ders | TC-CRS-01…10, TC-DB-05 | Tam |
| FR-17 – FR-27 Not | TC-GR-01…16 | Tam |
| FR-28 – FR-35 Hesaplama | TC-GRD-01…10, TC-GR-09/10/11 | Tam |
| FR-36 – FR-44 Rapor | TC-RPT-01…08 | Tam |
| FR-45 – FR-50 Veri/Genel | TC-DB-01…06, TC-DEMO-01…03, UI-01…08 | Tam |
| FR-51 – FR-56 Hesap/Giriş | `test_auth.py`, `test_security.py`, `test_gui.py` | Tam |
| FR-57 – FR-64 Kayıt/Portal/Mesaj | `test_messages.py`, `test_grade_sheet.py`, `test_gui.py` | Tam |
| FR-65 – FR-68 Dönem kapanışı | `test_semesters.py` | Tam |
| FR-69 – FR-73 Devamsızlık | `test_attendance.py`, `test_integration.py`, `test_gui.py` | Tam |
| FR-74 – FR-77 Excel | `test_excel_export.py`, `test_security.py` | Tam |
| FR-78 – FR-84 Öğrenci İşleri, giriş türü | `test_registrar.py`, `test_gui.py` | Tam (FR-83 manuel) |
| FR-85 – FR-86 Öğretmen yetki kapsamı | `test_teacher_scope.py`, `test_gui.py` | Tam |
| NFR-01 – NFR-24 | Ölçüm, statik analiz, güvenlik taraması, GUI testleri | Tam |

**Must gereksinimlerin tamamı** en az bir test veya manuel doğrulama ile kontrol edilmiştir. Should/Could gereksinimleri de kapsanmıştır; gelecek sürüm özellikleri kapsam dışıdır.

## 5.5 Bulgular

1. **Hesaplama doğruluğu:** Harf notu sınırları (89.99 → BA, 59.99 → FD gibi) parametrik testlerle tam kapsanmıştır. Yuvarlama kaynaklı sınır hatası gözlenmemiştir.
2. **Veri bütünlüğü:** Cascade ve transaction testleri, hata durumunda yetim kayıt oluşmadığını göstermiştir.
3. **Rapor çıktısı:** PDF ve CSV dosyaları geçerli biçimde üretilmekte; boş veritabanı ve eksik klasör senaryoları çökme yaratmamaktadır.
4. **Türkçe karakter:** CSV `utf-8-sig` ile Excel uyumludur; PDF'te Unicode font çözümlemesi kullanılır.
5. **Kalite kapısı:** flake8 ve pylint sonuçları temizdir; CI aynı kontrolleri otomatikleştirir.
6. **Kullanılabilirlik:** GUI testlerinde giriş, öğretmen sekmeleri ve öğrenci portalı hatasız çalışmıştır.
7. **Dönem kilidi:** Servis kontrolü atlanarak doğrudan SQL yazılsa bile tetikleyiciler kapalı dönemde değişikliği engellemiştir.
8. **Devamsızlık:** 4. devamsız haftada öğrenci geçer, 5. haftada DZ olur; GNO buna göre düşer.
9. **Güvenlik:** bandit ilk taramada 2 düşük bulgu vermiş (HK-01, HK-02), düzeltme sonrası 0'a inmiştir.

# 6. Sonuçlar

## 6.1 Sonuç

Öğrenci Not Takip Sistemi sürüm 2.1, tanımlanan **Must** gereksinimlerin tamamını (FR-01…FR-86) karşılamaktadır. 371 otomatik testin tamamı geçmiş, iş katmanı kapsamı %100'e, arayüz kapsamı %81'e ulaşmış; flake8, pylint ve bandit temiz sonuç vermiştir. pip-audit: 1 yeni bildirim: Pillow CVE-2026-137940 (22.12.2026, orta; düzeltilmiş sürüm henüz yok).

Yazılım final teslimi için **hazırdır**. Açık kalan tek madde, gerçek bir öğretim görevlisi ve öğrenciyle yapılacak kullanıcı kabul testidir (HK-07); senaryolar `docs/guvenlik_performans_uat.md` içinde hazırdır.

## 6.2 Öneriler

1. Kullanıcı kabul testi (UAT) gerçek bir öğretim görevlisi ve öğrenciyle yapılmalı (HK-07).
2. Arayüz kapsamı `forms.py` ve `students_tab.py` diyalog dallarıyla %85'e çıkarılmalı.
3. Excel sınıf raporunda karne hesabı önbelleğe alınmalı (HK-06).
4. 10.000+ öğrencide arama için FTS5 değerlendirilmeli.

## 6.3 Teslim Durumu

| Öğe | Durum |
| --- | --- |
| Kaynak kod | Hazır |
| Test betikleri | Hazır (371 test) |
| Güvenlik / performans / UAT dokümanı | Hazır (`docs/guvenlik_performans_uat.md`), UAT oturumu ekipte |
| Test raporu | Bu doküman |
| Kalite metrikleri | Hazır (`docs/kalite.md`) |
| CI yapılandırması | Hazır |
| Açık işlevsel hata | Yok |

# 7. Ekler

## 7.1 Tam pytest Çıktısı

```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0
rootdir: C:\Users\Abbas\OneDrive\Masaüstü\ogrenci-not-takip
configfile: pytest.ini
testpaths: tests
plugins: platformdirs-4.14.2, cov-7.1.0
collected 371 items

tests\test_attendance.py .............................                   [  7%]
tests\test_auth.py .....................                                 [ 13%]
tests\test_boundaries.py ............................................... [ 26%]
.....................................                                    [ 36%]
tests\test_courses.py ..................                                 [ 40%]
tests\test_database.py ......                                            [ 42%]
tests\test_demo_data.py ................                                 [ 46%]
tests\test_excel_export.py .....                                         [ 48%]
tests\test_grade_sheet.py .........                                      [ 50%]
tests\test_grades.py ............................                        [ 58%]
tests\test_grading.py ..............................                     [ 66%]
tests\test_gui.py ...................                                    [ 71%]
tests\test_integration.py ...                                            [ 72%]
tests\test_login_view.py ..                                              [ 72%]
tests\test_messages.py ..........                                        [ 75%]
tests\test_migration.py .....                                            [ 76%]
tests\test_performance.py .                                              [ 77%]
tests\test_registrar.py ...............                                  [ 81%]
tests\test_reports.py .........                                          [ 83%]
tests\test_security.py ...........................                       [ 90%]
tests\test_semesters.py .............                                    [ 94%]
tests\test_students.py ..................                                [ 99%]
tests\test_teacher_scope.py ...                                          [100%]

=============================== tests coverage ================================
______________ coverage: platform win32, python 3.12.10-final-0 _______________

Name                                 Stmts   Miss  Cover   Missing
------------------------------------------------------------------
app\__init__.py                          2      0   100%
app\config.py                           18      0   100%
app\database.py                         97      0   100%
app\demo_data.py                       185      0   100%
app\errors.py                            7      0   100%
app\grading.py                          41      0   100%
app\models.py                          162      0   100%
app\services\__init__.py                11      0   100%
app\services\attendance_service.py      69      0   100%
app\services\auth_service.py           108      0   100%
app\services\course_service.py          74      0   100%
app\services\department_service.py      47      0   100%
app\services\enrollment_service.py      34      0   100%
app\services\excel_export.py            46      0   100%
app\services\grade_service.py          206      0   100%
app\services\message_service.py         96      0   100%
app\services\report_service.py         237      0   100%
app\services\semester_service.py        42      0   100%
app\services\student_service.py         64      0   100%
app\validators.py                       85      0   100%
------------------------------------------------------------------
TOTAL                                 1631      0   100%
======================= 371 passed in 162.17s (0:02:42) =======================
```

## 7.2 Test Envanteri

Dosya başına test sayıları Bölüm 3.2'deki tablodadır (toplam 371, parametrik çarpanlar dahil).

## 7.3 Kullanılan Fixture'lar

| Fixture | Sağladığı |
| --- | --- |
| `db` | `tmp_path/test.db` üzerinde yeni `Database`, test sonunda kapanır |
| `student_service` | `StudentService(db)` |
| `course_service` | `CourseService(db)` |
| `grade_service` | `GradeService(db)` |
| `report_service` | `ReportService(student_service, grade_service)` |
| `sample` | 1 öğrenci, 2 ders, 3 not içeren `SimpleNamespace` |
| `semester_service`, `attendance_service`, `auth_service`, `message_service` | v2.0/2.1 servisleri |
| `root` (GUI) | Gizli `tk.Tk`; ekran yoksa modül atlanır |

## 7.4 Test–Gereksinim İzlenebilirliği

| Test dosyası | Karşıladığı gereksinimler |
| --- | --- |
| `test_grading.py` | FR-28 – FR-35 |
| `test_grades.py` | FR-17 – FR-27, FR-28 – FR-35 |
| `test_students.py` | FR-01 – FR-08 |
| `test_courses.py` | FR-09 – FR-16 |
| `test_reports.py` | FR-36 – FR-44 |
| `test_database.py` | FR-45, FR-46, NFR-06, NFR-07 |
| `test_demo_data.py` | FR-47 |
| Manuel duman testi | FR-48 – FR-50, NFR-03, NFR-04, NFR-19 |
| `test_auth.py`, `test_security.py` | FR-51 – FR-56, FR-64, FR-77, NFR-13, NFR-22 |
| `test_messages.py`, `test_grade_sheet.py` | FR-57 – FR-63 |
| `test_semesters.py` | FR-65 – FR-68 |
| `test_attendance.py` | FR-69 – FR-72 |
| `test_excel_export.py` | FR-74 – FR-76 |
| `test_gui.py` | FR-52, FR-60, FR-66, FR-69, FR-73, NFR-23 |
| `test_migration.py` | NFR-20, NFR-24 |
| `test_performance.py` | NFR-02 |
