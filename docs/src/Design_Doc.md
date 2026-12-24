# 1. Giriş

## 1.1 Amaç

Bu doküman, Öğrenci Not Takip Sistemi'nin (ONTS) yazılım mimarisini, bileşenlerini, veri yapısını, arayüz tasarımını ve teknik kararlarını açıklar. Doküman; gereksinim dokümanındaki davranışların kodda nasıl karşılandığını göstermek, bakım yapacak geliştiriciye yol haritası sunmak ve tasarımın test edilebilirliğini ortaya koymak amacıyla hazırlanmıştır.

## 1.2 Kapsam

Kapsam; `main.py`, `app/` altındaki tüm katmanlar, SQLite şeması, PDF/CSV üretimi, hata yönetimi, arayüz yerleşimi ve dağıtım/çalıştırma biçimidir. Test kodunun ayrıntıları Test Sonuçları dokümanında, kodlama kuralları Coding Standards dokümanında ele alınır.

## 1.3 Tasarım İlkeleri

Tasarım aşağıdaki ilkelere dayanır:

1. **Katmanların ayrılması:** Arayüz, iş kuralları ve veri erişimi birbirinden ayrıdır; bağımlılık tek yönlüdür.
2. **Saf hesaplama:** Not kuralları veritabanından bağımsız fonksiyonlarla ifade edilir; kolay ve hızlı test edilir.
3. **Tek sorumluluk:** Her servis yalnızca kendi varlık alanından sorumludur.
4. **Savunmacı doğrulama:** Aynı kural hem serviste hem veritabanında (CHECK/UNIQUE/FK) uygulanır.
5. **Kullanıcıya anlamlı hata:** Teknik istisnalar kullanıcı diline çevrilir.
6. **Basitlik:** Küçük ölçekli proje için sunucu, ORM veya harici bağımlılık eklenmez.

# 2. Sistem Genel Bakış

## 2.1 Problem ve Çözüm

Öğretim görevlisinin notları Excel veya kâğıt üzerinde tutması; formül hatası, sürüm karmaşası ve rapor üretiminde zaman kaybı yaratır. ONTS, tek bir masaüstü uygulamasında:

- öğrenci ve ders kayıtlarını,
- sınav türüne göre ağırlıklı notları,
- otomatik harf notu ve GNO'yu,
- PDF/CSV karne ve sınıf raporlarını

bir araya getirir. Veri yerel SQLite dosyasında tutulur; internet veya sunucu gerekmez.

## 2.2 Temel Yetenekler

| Yetenek | Bileşen | Çıktı |
| --- | --- | --- |
| Öğrenci yönetimi | `StudentService`, `StudentsTab` | Liste, arama, CRUD |
| Ders yönetimi | `CourseService`, `CoursesTab` | Liste, arama, CRUD |
| Not yönetimi | `GradeService`, `GradesTab` | Not listesi, özet |
| Hesaplama | `grading.py` | Ortalama, harf, katsayı, GNO |
| Raporlama | `ReportService`, `excel_export.py`, `ReportsTab` | Önizleme, PDF, CSV, Excel |
| Hesap ve giriş (v2.0) | `AuthService`, `LoginView`, `SetupView` | Rol tabanlı oturum, PBKDF2 |
| Ders kaydı (v2.0) | `EnrollmentService` | Öğrenci–ders ilişkisi |
| Portal ve mesaj (v2.0) | `MessageService`, `StudentPortal`, `MessagesView` | Öğrenci ekranları, mesajlaşma |
| Dönem kapanışı (v2.1) | `SemesterService`, `GradesTab` | Dönem filtresi, not kilidi |
| Devamsızlık (v2.1) | `AttendanceService`, `AttendanceTab` | Haftalık yoklama, DZ işaretleme |
| Veri yönetimi | `Database`, `demo_data.py` | Şema, sürüm geçişi, transaction, yedek, demo |
| Kalite | `tests/`, CI | 371 test, %100 iş katmanı kapsamı, statik analiz, güvenlik taraması |

## 2.3 Bağlam Diyagramı

Sistem tek veritabanı dosyasıyla çalışır; öğretmen ve öğrenci hesapları aynı dosyayı kullanır. Dış bağımlılıklar yalnızca yerel dosya sistemi, SQLite ve PDF fontlarıdır; uygulama ağ bağlantısı kurmaz.

![Kullanım durumu diyagramı](../diagrams/kullanim-durumu.png)

| Aktör / sistem | Etkileşim | Yön |
| --- | --- | --- |
| Öğretim görevlisi | Form, liste, menü, yoklama, dönem kapanışı | Girdi |
| Öğrenci | Portal ekranları, mesaj | Girdi / görüntüleme |
| SQLite dosyası | Okuma/yazma | Çift yönlü |
| Dosya sistemi | PDF/CSV/Excel kaydı, yedek | Çıktı |
| Sistem fontları | PDF Türkçe karakter | Girdi |

# 3. Mimari Tasarım

## 3.1 Katmanlı Mimari

Uygulama üç ana katman ve iki destek modülünden oluşur:

![Mimari diyagram](../diagrams/mimari.png)

| Katman | Paket / dosyalar | Sorumluluk | Bağımlılık |
| --- | --- | --- | --- |
| Sunum | `app/ui/*` | Widget'lar, kullanıcı etkileşimi, mesajlar | Servisler |
| İş | `app/services/*`, `grading.py`, `validators.py` | İş kuralları, hesaplama, doğrulama, rapor | Veri katmanı |
| Veri | `app/database.py`, `app/models.py` | Bağlantı, şema, transaction, modeller | SQLite |
| Altyapı | `app/config.py`, `app/errors.py`, `app/demo_data.py` | Sabitler, hatalar, demo veri | - |
| Giriş | `main.py` | CLI, veritabanı açılışı, pencere başlatma | Tümü |

**Bağımlılık kuralı:** Oklar yalnızca yukarıdan aşağıya doğrudur: `ui → services → database`. `database.py` hiçbir servisi, servisler hiçbir UI sınıfını import etmez. `grading.py` hiçbir uygulama modülüne bağımlı değildir; bu sayede saf fonksiyon olarak test edilir.

## 3.2 Modül Sorumlulukları

| Modül | Genel sorumluluk | Öne çıkan semboller |
| --- | --- | --- |
| `app/config.py` | Sabitler, yollar, ağırlıklar, dönemler | `APP_NAME`, `DEFAULT_WEIGHTS`, `EXAM_TYPES` |
| `app/database.py` | Bağlantı, şema, transaction | `Database`, `SCHEMA` |
| `app/models.py` | Değişmez veri modelleri | `Student`, `Course`, `Grade`, `StudentReport` |
| `app/grading.py` | Saf hesaplama | `weighted_average`, `letter_grade`, `compute_gpa` |
| `app/validators.py` | Girdi temizleme/doğrulama | `parse_decimal`, `parse_date`, `validate_email` |
| `app/errors.py` | Hata hiyerarşisi | `AppError`, `ValidationError`, `NotFoundError` |
| `app/demo_data.py` | Örnek veri | `load_demo_data` |
| `app/services/student_service.py` | Öğrenci CRUD + arama | `StudentService` |
| `app/services/course_service.py` | Ders CRUD + arama | `CourseService` |
| `app/services/grade_service.py` | Not CRUD, karne, sınıf özeti | `GradeService` |
| `app/services/report_service.py` | PDF/CSV/Excel/önizleme | `ReportService`, `ReportPDF` |
| `app/services/excel_export.py` | xlsx yazımı, formül enjeksiyonu koruması | `Sheet`, `write_workbook`, `excel_safe` |
| `app/services/auth_service.py` | Hesaplar, parola özeti, giriş | `AuthService`, `hash_password`, `verify_password` |
| `app/services/enrollment_service.py` | Ders kayıtları | `EnrollmentService` |
| `app/services/message_service.py` | Mesajlar, alıcı izinleri | `MessageService` |
| `app/services/semester_service.py` | Dönem listesi, kapanış | `SemesterService` |
| `app/services/attendance_service.py` | Yoklama, devamsızlık sınırı | `AttendanceService`, `is_over_limit` |
| `app/ui/attendance_tab.py` | Devamsızlık ekranı | `AttendanceTab` |
| `app/ui/login.py`, `student_portal.py`, `messages.py` | Giriş, öğrenci portalı, mesajlar | `LoginView`, `StudentPortal`, `MessagesView` |
| `app/ui/app_window.py` | Ana pencere, menü, durum çubuğu | `AppWindow` |
| `app/ui/*_tab.py` | Sekme yerleşimleri | `StudentsTab`, `CoursesTab`, `GradesTab`, `ReportsTab` |
| `app/ui/common.py` | Tema ve ortak widget yardımcıları | `configure_styles`, `make_tree`, `show_error` |

## 3.3 Çalışma Zamanı Görünümü

1. `main.py` argümanları ayrıştırır ve `Database` oluşturur.
2. `Database.__init__` dosyayı açar, `PRAGMA foreign_keys = ON` uygular ve şemayı oluşturur.
3. `Database` eksik şema sürümlerini (2: hesaplar/mesajlar, 3: dönemler, 4: yoklama) sırayla ve her birini tek işlemde uygular; var olan dosyadan önce otomatik yedek alır.
4. `AppWindow` dokuz servisi, öğretmen sekmelerini ve öğrenci portalını oluşturur; giriş ekranını gösterir.
5. Giriş sonrası rolüne göre öğretmen paneli veya öğrenci portalı açılır; görünen ekran yenilenir.
6. Kullanıcı eylemi → sekme → servis → veritabanı zinciri çalışır.
7. Başarılı işlemde `notify_change()` görünen ekranı yeniler ve durum çubuğunu günceller.
8. Kapanışta `WM_DELETE_WINDOW` bağlantıyı kapatır.

# 4. Ayrıntılı Tasarım

## 4.1 Veri Modelleri

Modeller `@dataclass` ile tanımlanır. Öğrenci, ders ve not modelleri `frozen=True` (değişmez) olup veritabanı satırından `from_row` sınıf metoduyla üretilir.

| Sınıf | Alanlar | Türetilmiş özellik | Kullanım |
| --- | --- | --- | --- |
| `Student` | `id`, `student_no`, `first_name`, `last_name`, `department`, `email`, `created_at` | `full_name`, `label` | Öğrenci listesi, form |
| `Course` | `id`, `code`, `name`, `credit`, `instructor`, `semester` | `label` | Ders listesi, not formu |
| `Grade` | `id`, `student_id`, `course_id`, `exam_type`, `score`, `weight`, `exam_date`, `course_code`, `course_name` | - | Not listesi |
| `CourseAverage` | `course_id`, `course_code`, `course_name`, `credit`, `average`, `letter`, `point`, `passed`, `grade_count`, `absence_fail` | `status` ("Devamsızlıktan Kaldı" dahil) | Karne satırı |
| `StudentReport` | `student`, `courses`, `gpa`, `total_credit` | `failed_count`, `status` | Karne özeti |
| `ClassSummary` | `student_id`, `student_no`, `full_name`, `department`, `course_count`, `gpa`, `failed_count`, `status` | - | Sınıf raporu |
| `User` | `id`, `username`, `role`, `full_name`, `student_id` | `is_teacher`, `is_student` | Oturum |
| `Message` | `id`, `sender_id`, `subject`, `body`, `target_type`, `read_at`, ... | `is_unread` | Mesaj listesi |
| `Semester` | `name`, `closed`, `closed_at`, `course_count` | `status` | Dönem kapanışı |
| `AttendanceRow` | `student`, `absent_weeks`, `recorded_weeks`, `over_limit`, `weeks` | `status` | Devamsızlık ekranı ve Excel |

**Neden dataclass?** Sözlüklerle çalışmak yerine tip güvenli, okunabilir ve otomatik `__eq__`/`__repr__` sağlayan nesneler elde edilir. `frozen=True`, modelin yanlışlıkla değiştirilmesini engeller.

## 4.2 Not Hesaplama Tasarımı

### 4.2.1 Ders Ağırlıklı Ortalaması

\[
\text{ortalama} = \frac{\sum_{i=1}^{n} (puan_i \times ağırlık_i)}{\sum_{i=1}^{n} ağırlık_i}
\]

- Ağırlığı sıfır veya negatif olan satırlar atlanır.
- Toplam ağırlık sıfırsa sonuç `None`'dur.
- Sonuç 2 ondalık basamağa yuvarlanır (`round(..., 2)`).

```python
def weighted_average(items):
    total_weight = 0.0
    total_score = 0.0
    for score, weight in items:
        if weight <= 0:
            continue
        total_score += float(score) * float(weight)
        total_weight += float(weight)
    if total_weight <= 0:
        return None
    return round(total_score / total_weight, 2)
```

### 4.2.2 Harf Notu ve Katsayı

| Alt sınır | Harf | Katsayı | Durum |
| --- | --- | --- | --- |
| 90.0 | AA | 4.0 | Geçti |
| 85.0 | BA | 3.5 | Geçti |
| 80.0 | BB | 3.0 | Geçti |
| 75.0 | CB | 2.5 | Geçti |
| 70.0 | CC | 2.0 | Geçti |
| 65.0 | DC | 1.5 | Geçti |
| 60.0 | DD | 1.0 | Geçti |
| 50.0 | FD | 0.5 | Kaldı |
| 0.0 | FF | 0.0 | Kaldı |

Ölçek büyükten küçüğe sıralı bir demettir; ilk eşleşen alt sınır kullanılır. Bu tasarım, `if/elif` zincirini veri odaklı bir tabloya dönüştürür ve yeni bir eşik eklemeyi kolaylaştırır. Geçme eşiği ayrı bir sabittir (`PASS_THRESHOLD = 60.0`).

### 4.2.3 GNO

\[
\text{GNO} = \frac{\sum_{j=1}^{m} (katsayı_j \times kredi_j)}{\sum_{j=1}^{m} kredi_j}
\]

- Yalnızca notu girilmiş dersler hesaba katılır.
- Kredisi sıfır veya negatif olan dersler atlanır.
- Ders yoksa GNO `None` döner ve arayüzde `-` gösterilir.

### 4.2.4 Akış

![Not hesaplama akışı](../diagrams/not-hesaplama.png)

## 4.3 Servis Tasarımı

### 4.3.1 `StudentService`

| Metot | Parametreler | Dönüş | İş kuralı |
| --- | --- | --- | --- |
| `add` | `student_no, first_name, last_name, department="", email=""` | `Student` | Doğrula, benzersizliği koru |
| `update` | `student_id, ...` | `Student` | Kayıt var mı, doğrula |
| `delete` | `student_id` | `None` | Yoksa `NotFoundError` |
| `get` | `student_id` | `Student` | Yoksa `NotFoundError` |
| `list` | `search=""` | `list[Student]` | Beş alanda `LIKE` arama |
| `count` | - | `int` | Toplam kayıt |

### 4.3.2 `CourseService`

| Metot | Parametreler | Dönüş | İş kuralı |
| --- | --- | --- | --- |
| `add` | `code, name, credit=3, instructor="", semester=""` | `Course` | Kodu büyük harfe çevir, benzersiz kıl |
| `update` | `course_id, ...` | `Course` | Kayıt var mı, doğrula |
| `delete` | `course_id` | `None` | Yoksa `NotFoundError` |
| `get` | `course_id` | `Course` | Yoksa `NotFoundError` |
| `list` | `search=""` | `list[Course]` | Kod, ad, görevli, dönem araması |
| `count` | - | `int` | Toplam kayıt |

### 4.3.3 `GradeService`

| Metot | Parametreler | Dönüş | İş kuralı |
| --- | --- | --- | --- |
| `add` | `student_id, course_id, exam_type, score, weight=None, exam_date=None` | `Grade` | Öğrenci/ders var mı, tür geçerli mi, tekillik |
| `update` | `grade_id, ...` | `Grade` | Kayıt var mı, tekillik |
| `delete` | `grade_id` | `None` | Yoksa `NotFoundError` |
| `get` | `grade_id` | `Grade` | Ders bilgisiyle birleşik |
| `list_by_student` | `student_id` | `list[Grade]` | Ders kodu + sınav türü sırası |
| `list_by_course` | `course_id` | `list[Grade]` | Puana göre azalan |
| `count` | - | `int` | Toplam not |
| `student_report` | `student_id`, `teacher_id=None` | `StudentReport` | Derslere göre grupla, hesapla |
| `class_summary` | `teacher_id=None` | `list[ClassSummary]` | Her öğrenci için karne özeti; öğretmen verilirse yalnızca onun dersleri ve öğrencileri |

`student_report` akışı:

```text
1. Öğrenciyi bul (yoksa NotFoundError).
2. Notları ders bilgisiyle birlikte çek.
3. Satırları course_id'ye göre grupla; her grupta (puan, ağırlık) listesi tut.
4. Her grup için weighted_average hesapla; None olanları atla.
5. Harf, katsayı, geçme durumu ve kredi ile CourseAverage oluştur.
6. compute_gpa ile GNO, toplam kredi ve kalan ders sayısını hesapla.
7. StudentReport döndür.
```

### 4.3.4 `ReportService`

| Metot | Çıktı | Biçim |
| --- | --- | --- |
| `student_csv(student_id, path)` | `Path` | `;` ayrımlı, `utf-8-sig` |
| `class_csv(path)` | `Path` | Sınıf özeti |
| `student_pdf(student_id, path)` | `Path` | A4, tablo, özet |
| `class_pdf(path)` | `Path` | A4, tüm öğrenciler |
| `student_preview(student_id)` | `str` | Sabit genişlikli metin |
| `class_preview()` | `str` | Sabit genişlikli metin |
| `student_xlsx(student_id, path)` | `Path` | Excel: karne + devamsızlık sütunu |
| `class_xlsx(path)` | `Path` | Excel: "Sınıf Özeti" ve "Ders Sonuçları" sayfaları |
| `attendance_xlsx(course_id, path)` | `Path` | Excel: H1-H14 yoklama tablosu |

PDF tarafında `ReportPDF(FPDF)` sınıfı ortak başlık, alt bilgi, sayfa numarası ve Türkçe font yönetimini üstlenir. Font çözümlemesi şu sırayla yapılır: Arial → Segoe UI → DejaVu Sans → Liberation Sans → Helvetica (latin-1 fallback). Böylece Windows, Linux ve macOS'ta çalışır.

### 4.3.5 `AuthService` (v2.0)

| Metot | İş kuralı |
| --- | --- |
| `create_teacher(username, full_name, password, password_again)` | Kullanıcı adı 3-32 karakter, parola politikası; ilk öğretmen sorumsuz dersleri üstlenir |
| `set_student_password(student_id, password, ...)` | Öğrenci portal hesabını açar veya şifreyi sıfırlar |
| `authenticate(username, password)` | Büyük/küçük harf duyarsız kullanıcı adı; bilinmeyen kullanıcıda da sahte özetle PBKDF2 çalışır |
| `change_password(user_id, current, new, new_again)` | Mevcut şifre doğrulanır |

Parola biçimi: `pbkdf2_sha256$200000$<tuz hex>$<özet hex>`; karşılaştırma `hmac.compare_digest` ile sabit zamanlıdır.

### 4.3.6 `EnrollmentService` ve 4.3.7 `MessageService` (v2.0)

- `enroll` / `unenroll`: mükerrer kayıt oluşmaz; notu olan kayıt silinemez.
- Mesaj hedefleri: öğretmen → öğrenci, sınıf (1-6), ders; öğrenci → yalnızca kayıtlı olduğu derslerin öğretmenleri.
- `get(user, id)` yalnızca gönderene veya alıcıya mesajı döndürür; diğerlerine `NotFoundError`.

### 4.3.8 `SemesterService` (v2.1)

| Metot | Dönüş | İş kuralı |
| --- | --- | --- |
| `list()` | `list[Semester]` | Derslerdeki dönemler + `semesters` tablosu, ders sayısıyla |
| `close(name)` / `reopen(name)` | `Semester` | Bilinmeyen dönem `NotFoundError`; zaten kapalı/açık ise `ValidationError` |
| `ensure_open(course_id)` | `None` | Ders kapalı dönemdeyse `ValidationError` |

`GradeService.add/update/delete/save_sheet` ve `AttendanceService.record/record_week` işlem öncesi `ensure_open` çağırır. Ayrıca `trg_grades_closed_*` ve `trg_attendance_closed_*` tetikleyicileri aynı kuralı veritabanında uygular (savunma derinliği). `CourseService.update`, kapalı döneme ait dersin dönemini değiştirmeyi reddeder.

### 4.3.9 `AttendanceService` (v2.1)

| Metot | Dönüş | İş kuralı |
| --- | --- | --- |
| `record(student_id, course_id, week, present)` | `None` | Hafta 1-14; öğrenci derse kayıtlı olmalı; aynı hafta güncellenir (UPSERT) |
| `record_week(course_id, week, absent_ids)` | `int` | Listede olmayan kayıtlı öğrenciler "geldi" yazılır; tek işlemde |
| `absent_weeks`, `is_over_limit` | `int`, `bool` | Devamsız hafta sayısı; > 4 ise sınır aşılmıştır |
| `course_summary`, `flagged` | `list[AttendanceRow]` | Ders bazında özet; sınırı aşanlar |
| `over_limit_courses(student_id)` | `set[int]` | Karne hesabında DZ uygulanacak dersler |

Kural sabitleri `app/config.py` içindedir: `TERM_WEEKS = 14`, `ABSENCE_LIMIT_RATIO = 0.30`, `MAX_ABSENT_WEEKS = 4`, `ABSENCE_LETTER = "DZ"`. `GradeService.student_report` ve `course_sheet`, sınırı aşan derste harfi DZ, katsayıyı 0.00 ve durumu "Devamsızlıktan Kaldı" yapar; böylece GNO otomatik düşer.

### 4.3.10 `DepartmentService` ve Öğrenci İşleri rolü (v2.1)

| Metot | Dönüş | İş kuralı |
| --- | --- | --- |
| `list()`, `get(id)` | `Department` | Bölüm ve öğrenci sayısı |
| `add(name)` | `Department` | 2-80 karakter; ad büyük/küçük harf duyarsız benzersiz |
| `rename(id, name)` | `Department` | Aynı işlemde `students.department` de güncellenir |
| `delete(id)` | `None` | Bölümde öğrenci varsa reddedilir |

`StudentService.add/update`, yeni bir bölüm adı girildiğinde onu `departments` tablosuna da kaydeder. `AuthService.create_registrar` Öğrenci İşleri hesabı açar; `authenticate(username, password, role)` girişte seçilen türü denetler ve tür uyuşmazlığını yalnızca şifre doğruysa bildirir (kullanıcı bilgisi sızmaz). Arayüzde `AppWindow.role_pages()` role göre üst menüyü belirler: Öğrenci İşleri yalnızca Öğrenciler, Bölümler, Dersler, Ders Kayıtları (`enrollments_tab.py`, `EnrollmentService` üzerinden) ve Raporlar ekranlarını görür; not ve yoklama ekranlarına geçiş engellenir.

## 4.4 Not Girişi Sıra Diyagramı

![Not girişi sıra diyagramı](../diagrams/not-girisi-sira.png)

Adımlar:

1. Kullanıcı öğrenci, ders, sınav türü, puan, ağırlık ve tarih girer.
2. `GradesTab`, `GradeService.add` çağırır.
3. Servis öğrenci ve dersin varlığını doğrular.
4. `validators` puan, ağırlık ve tarihi ayrıştırır.
5. Aynı üçlü varsa `sqlite3.IntegrityError` → `ValidationError` dönüşümü yapılır.
6. Kayıt eklenirse `Grade` nesnesi döner; arayüz listeyi ve özeti yeniler.

## 4.5 Doğrulama Tasarımı

| Katman | Doğrulama | Örnek |
| --- | --- | --- |
| Arayüz | Seçim kontrolü, boş form uyarısı | "Önce bir öğrenci seçin." |
| Servis | İş kuralı ve biçim | `parse_decimal`, `parse_date`, regex |
| Veritabanı | Bütünlük | `CHECK`, `UNIQUE`, `FOREIGN KEY` |

Aynı kuralın iki katmanda bulunması bilinçlidir: arayüz kullanıcıyı yönlendirir, veritabanı ise kod hatası veya eşzamanlı erişim durumunda bile bozuk veriyi engeller.

## 4.6 Hata Yönetimi Tasarımı

```text
Kullanıcı girdisi
   │
   ▼
validators ── ValidationError ──┐
   │                             │
   ▼                             │
servis ── NotFoundError ─────────┤
   │                             │
   ▼                             │
SQLite ── IntegrityError ──► ValidationError
   │
   ▼
UI: AppError yakala → messagebox.showerror
```

- Teknik istisnalar servis sınırında kullanıcı diline çevrilir.
- UI yalnızca `AppError` bilir; `sqlite3` hatası doğrudan gösterilmez.
- Beklenmeyen istisnalar `main.py` düzeyinde traceback ile korunur.

## 4.7 Rapor Üretim Tasarımı

### PDF

1. `ReportPDF` oluşturulur; Unicode font varsa eklenir.
2. `add_page()` ile A4 sayfa açılır.
3. Öğrenci bilgisi ve bölüm başlıkları çizilir.
4. `_draw_table` başlık + zebra satırları yazar; uzun metin `_shorten` ile kısaltılır.
5. Özet (GNO, kredi, kalan ders, durum) `multi_cell` ile yazılır.
6. `output(path)` dosyayı üretir; hedef klasör yoksa oluşturulur.

### CSV

1. `csv.writer` ile `;` ayırıcı ve `utf-8-sig` açılır.
2. Öğrenci karne dosyasında önce anahtar-değer bloğu, boş satır, sonra ders tablosu yazılır.
3. `utf-8-sig`, Excel'in Türkçe karakterleri doğru açmasını sağlar.
4. `=`, `+`, `-`, `@` ile başlayan hücreler `'` ile düz metne çevrilir (formül enjeksiyonu).

### Excel (xlsx)

1. `excel_export.write_workbook` her `Sheet` için başlık, bilgi satırları ve koyu zeminli tablo başlığı yazar.
2. Başlık satırı dondurulur; sütun genişlikleri içeriğe göre (8-50) ayarlanır.
3. `=` ile başlayan kullanıcı metni `'` önekiyle yazılır; openpyxl'in formül olarak yorumlaması engellenir.

## 4.8 Demo Veri Tasarımı

`demo_data.py`, ayrı bir demo veritabanına (`data/demo.db`) 4 öğretmen, 8 ders, 30 öğrenci (portal hesaplarıyla), notlar, mesajlar ve ilk 10 haftanın yoklamasını yükler. Sabit tohumlu (`random.Random`) üreteçler sayesinde veri her seferinde aynıdır. Her dersin son öğrencisi devamsızlık sınırını aşar; böylece DZ durumu demoda görülebilir. Demo veritabanı zaten doluysa hiçbir şeye dokunulmaz; gerçek veri içeren veritabanına demo yükleme reddedilir.

# 5. Veri Tasarımı

## 5.1 ER Diyagramı

![ER diyagramı](../diagrams/er.png)

## 5.2 Şema

```sql
CREATE TABLE students (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_no  TEXT    NOT NULL UNIQUE,
    first_name  TEXT    NOT NULL,
    last_name   TEXT    NOT NULL,
    department  TEXT    NOT NULL DEFAULT '',
    email       TEXT    NOT NULL DEFAULT '',
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE courses (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT    NOT NULL UNIQUE,
    name        TEXT    NOT NULL,
    credit      INTEGER NOT NULL DEFAULT 3 CHECK (credit BETWEEN 1 AND 10),
    instructor  TEXT    NOT NULL DEFAULT '',
    semester    TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE grades (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    course_id   INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    exam_type   TEXT    NOT NULL,
    score       REAL    NOT NULL CHECK (score BETWEEN 0 AND 100),
    weight      REAL    NOT NULL DEFAULT 1 CHECK (weight > 0),
    exam_date   TEXT    NOT NULL DEFAULT (date('now')),
    UNIQUE (student_id, course_id, exam_type)
);

CREATE INDEX idx_grades_student ON grades(student_id);
CREATE INDEX idx_grades_course ON grades(course_id);

-- Sürüm 2: users, enrollments, messages, message_recipients, meta
-- (students.class_year ve courses.teacher_id sütunları eklenir)

-- Sürüm 3: dönem sonu kapanışı
CREATE TABLE semesters (
    name       TEXT    PRIMARY KEY,
    closed     INTEGER NOT NULL DEFAULT 0 CHECK (closed IN (0, 1)),
    closed_at  TEXT
);
CREATE TRIGGER trg_grades_closed_insert BEFORE INSERT ON grades
    WHEN EXISTS (SELECT 1 FROM courses c JOIN semesters s ON s.name = c.semester
                 WHERE c.id = NEW.course_id AND s.closed = 1)
    BEGIN SELECT RAISE(ABORT, 'DONEM_KAPALI'); END;
-- trg_grades_closed_update: OLD veya NEW ders kapalıysa güncelleme reddedilir

-- Sürüm 4: devamsızlık
CREATE TABLE attendance (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    course_id   INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    week        INTEGER NOT NULL CHECK (week BETWEEN 1 AND 14),
    present     INTEGER NOT NULL CHECK (present IN (0, 1)),
    UNIQUE (student_id, course_id, week)
);
CREATE INDEX idx_attendance_course ON attendance(course_id, student_id);
-- trg_attendance_closed_insert / _update: kapalı dönemde yoklama değişmez
```

```sql
-- Sürüm 5: users tablosu role CHECK'i genişletilerek yeniden kurulur
--   role IN ('teacher', 'student', 'registrar')
CREATE TABLE departments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
-- Öğrencilerdeki dolu bölüm adları departments tablosuna aktarılır.
```

Şema sürümü `PRAGMA user_version` ile izlenir. `Database._migrate`, eksik her sürümü sırayla, her birini `BEGIN IMMEDIATE ... COMMIT` içinde uygular; hata olursa o sürüm tamamen geri alınır (`test_failed_migration_rolls_back`). Sürüm 5 gibi tablo yeniden kurulan adımlar için yabancı anahtar denetimi işlem dışında kapatılır; her adımdan sonra `PRAGMA foreign_key_check` ile adımın yeni bir bütünlük sorunu eklemediği doğrulanır (`test_registrar.py`).

## 5.3 İlişkiler ve Bütünlük

| İlişki | Kardinalite | Silme davranışı |
| --- | --- | --- |
| `students` → `grades` | 1 : N | `ON DELETE CASCADE` |
| `courses` → `grades` | 1 : N | `ON DELETE CASCADE` |
| `students` ↔ `courses` (`enrollments`) | N : M | `ON DELETE CASCADE` |
| `students` → `users` | 1 : 0..1 | `ON DELETE CASCADE` |
| `users` → `courses.teacher_id` | 1 : N | `ON DELETE SET NULL` |
| `users` → `messages` / `message_recipients` | 1 : N | `ON DELETE CASCADE` |
| `students` / `courses` → `attendance` | 1 : N | `ON DELETE CASCADE` |
| `semesters` → `courses` (ad üzerinden) | 1 : N | Tetikleyicilerle kilit |

- `PRAGMA foreign_keys = ON` her bağlantıda çalıştırılır; aksi halde SQLite FK kısıtlarını uygulamaz.
- `UNIQUE (student_id, course_id, exam_type)` iş kuralını veritabanı düzeyinde garanti eder.
- `CHECK` kısıtları puan, ağırlık ve kredi aralığını korur.
- Silme sırasında notların otomatik silinmesi, yetim kayıt oluşmasını engeller.

## 5.4 Normalizasyon

Şema **3. Normal Form**'a yakındır:

- Her tablo tek bir varlığı temsil eder.
- Ders kodu ve adı yalnızca `courses` tablosunda tutulur; `grades` kaydı `course_id` ile ilişkilendirilir.
- Hesaplanan değerler (ortalama, harf, GNO) saklanmaz; her okumada türetilir. Bu, veri tutarsızlığını önler ve kural değiştiğinde yeniden hesaplamayı garantiler.
- Rapor sorguları `JOIN` ile ders bilgisini getirir; denormalizasyon yalnızca okuma kolaylığı için sorgu düzeyinde yapılır.

## 5.5 İndeksleme ve Performans

| İndeks | Amaç |
| --- | --- |
| `students.student_no` (UNIQUE) | Numarayla arama ve tekillik |
| `courses.code` (UNIQUE) | Kodla arama ve tekillik |
| `idx_grades_student` | Öğrenci karnesi |
| `idx_grades_course` | Ders bazlı listeleme |
| `grades(student_id, course_id, exam_type)` (UNIQUE) | Tekillik ve üçlü arama |
| `idx_attendance_course` | Ders bazında yoklama özeti |
| `attendance(student_id, course_id, week)` (UNIQUE) | Tekillik ve UPSERT |
| `idx_enrollments_course`, `idx_recipients_user` | Ders listesi, okunmamış mesaj sayısı |

`LIKE '%metin%'` aramaları büyük veri kümelerinde indeksten yararlanmaz; küçük ölçekli kullanım için kabul edilebilir. Gelecekte FTS5 veya ayrı arama tablosu değerlendirilebilir.

## 5.6 Yedekleme ve Kurtarma

- Menü → **Dosya → Veritabanını Yedekle** SQLite `backup` API'sini kullanır.
- Yedek, açık bağlantıdan tutarlı bir kopya üretir; dosya kopyalamaktan daha güvenlidir.
- Geri yükleme, yedek dosyasının `data/notlar.db` üzerine kopyalanmasıyla yapılır (uygulama kapalıyken).
- Şema güncellemesinden önce var olan dosyanın otomatik yedeği alınır (`notlar.v<sürüm>-yedek.db`).

# 6. Kullanıcı Arayüzü Tasarımı

## 6.1 Yerleşim Modeli

Ana pencere giriş ekranıyla açılır. Rol seçildikten sonra iki kabuktan biri görünür:

```text
Öğretmen paneli                         Öğrenci portalı
┌──────────────────────────────┐        ┌────────┬───────────────────┐
│ AkademiPusula  Üst gezinme   │        │ Menü   │ Öğrenci seçimi    │
├──────────────────────────────┤        │ Ana    ├───────────────────┤
│ Özet kartları                │        │ Sayfa  │ Karne özeti       │
│ Form + liste + özet          │        │ ...    │ Ders / not / GNO  │
├──────────────────────────────┤        │        │ Ofis / mesaj      │
│ Durum çubuğu                 │        ├────────┴───────────────────┤
└──────────────────────────────┘        │ Durum çubuğu              │
                                        └───────────────────────────┘
```

Öğretmen gezinmesi Ana Sayfa, Dersler, Öğrenciler, Notlar, Not Dökümü ve Mesajlar
eşyalarından; öğrenci gezinmesi sol kenar çubuğundaki altı ekrandan oluşur.

## 6.2 Görsel Dil

| Öğe | Değer | Gerekçe |
| --- | --- | --- |
| Arka plan | `#FAF8FF` | Açık, sakin zemin |
| Kart | `#FFFFFF` | İnce `#C5C5D3` çizgiyle ayrılan yüzeyler |
| Öğretmen vurgusu | `#00236F` | Kurumsal lacivert kimlik |
| Öğrenci vurgusu | `#006A63` | Sakin turkuaz kimlik |
| İkincil yüzey | `#F4F3FA` | Tablo başlıkları ve kenar çubuğu |
| Başarı / uyarı / hata | `#DCFCE7` / `#FEF3C7` / `#FFDAD6` | Durum rozetleri |
| Metin | `#1A1B21` | Yüksek kontrast |
| Pasif metin | `#444651` | İkincil bilgi |
| Font | Segoe UI 10 pt, sayısal alanlarda Consolas | Windows uyumu, okunabilirlik |
| Satır yüksekliği (tablo) | 30 px | Okunabilir yoğun tablo |

## 6.3 Rol ve Ekran Kabukları

### Giriş ve rol seçimi

![Giriş ve rol seçimi](../ekran-giris.png)
<p class="caption">Şekil 6.1 — Giriş ekranı: kullanıcı grubu seçimi ve giriş formu</p>

- Sol panelde ürün adı, kısa tanım, üç rolün tanıtımı ve sürüm.
- Sağda bitişik **Öğrenci** / **Öğretmen** / **Öğrenci İşleri** düğmeleri, kullanıcı adı ve şifre alanları.
- Grup değişince altındaki yardım metni güncellenir. Hesap adları ekranda listelenmez.

### Öğretmen ana sayfası

![Öğretmen ana sayfası](../ekran-ogretmen-ana.png)
<p class="caption">Şekil 6.2 — Öğretmen ana sayfası: özet kartları ve hızlı işlemler</p>

- Üst yatay gezinme: Ana Sayfa, Dersler, Öğrenciler, Notlar, Not Dökümü, Mesajlar.
- Dört özet kartı: Öğrenci, Ders, Not Kaydı ve Ders Ortalaması.
- Derslerim ve Son Notlar panelleri; "Not Dökümü Oluştur" ve "Yeni Not Gir" kısayolları.

### Öğrenci ana sayfası

![Öğrenci ana sayfası](../ekran-ogrenci-ana.png)
<p class="caption">Şekil 6.3 — Öğrenci portalı: sol kenar çubuğu ve karne özeti</p>

- Sol kenar çubuğu: Ana Sayfa, Derslerim, Notlarım, Not Ortalamam, Ofis Saatleri, Mesajlar.
- Üstte öğrenci seçimi; seçim tüm öğrenci ekranlarına uygulanır.
- Genel Not Ortalaması, Toplam Kredi, Geçilen Ders ve Kalan Ders kartları.

## 6.4 İşlem Ekranları

### Öğrenciler

![Öğrenciler sekmesi](../ekran-ogrenciler.png)
<p class="caption">Şekil 6.4 — Öğrenciler ekranı: form, eylemler, arama ve liste</p>

- Üstte `LabelFrame` içinde 5 alanlı form.
- Form altında Güncelle / Formu Temizle; Ekle ve Sil yalnızca Öğrenci İşleri'nde görünür.
- Öğretmende liste, derslerini alan öğrencilerle sınırlıdır.
- Altta arama kutusu, sayaç ve `Treeview`.
- Satır seçimi formu doldurur; seçim kaybolursa form temizlenir.

### Dersler

![Dersler sekmesi](../ekran-dersler.png)
<p class="caption">Şekil 6.5 — Dersler ekranı (Öğrenci İşleri): ders kodu, ad, kredi ve dönem yönetimi</p>

- Form: Ders Kodu, Ders Adı, Kredi (Spinbox), Öğretim Görevlisi, Dönem (Combobox).
- Liste: Kod, Ders Adı, Kredi, Öğretim Görevlisi, Dönem.
- Öğretmende form gizlidir; yalnızca kendi derslerinin listesi görünür.
- Kredi varsayılanı 3; kod büyük harfe çevrilir.

### Notlar

![Notlar sekmesi](../ekran-notlar.png)
<p class="caption">Şekil 6.6 — Notlar ekranı: dönem ve ders seçimi</p>

- Üç adımlı akış: dönem ve ders seçimi → öğrenci seçimi → notu ekleme veya düzenleme.
- Yalnızca öğretmenin sorumlu olduğu dersler listelenir; **Toplu Not Girişi** ile bütün sınıf tek ekranda girilir.
- Sınav türü değiştiğinde ağırlık otomatik güncellenir.
- Aynı ders/tür için ikinci kayıt veritabanı tarafından engellenir.

### Raporlar

![Raporlar sekmesi](../ekran-raporlar.png)
<p class="caption">Şekil 6.7 — Raporlar ekranı: önizleme ve PDF/CSV dışa aktarma</p>

- Üstte öğrenci seçimi ve "Önizlemeyi Yenile".
- Ortada monospace `Text` önizleme (yatay/dikey kaydırma).
- Altta dışa aktarma düğmeleri ve klasör açma.
- "Tüm sınıf (özet)" varsayılan seçenektir.

### Not Dökümü ve Mesajlar

![Not dökümü](../ekran-not-dokumu.png)
<p class="caption">Şekil 6.8 — Not dökümü: sınıf özeti, arama ve dışa aktarma</p>

![Mesajlar](../ekran-mesajlar.png)
<p class="caption">Şekil 6.9 — Mesajlar: konuşma listesi ve yanıt alanı</p>

## 6.5 Durum Geçişleri

| Ekran durumu | Tetikleyici | Görünüm |
| --- | --- | --- |
| Boş veritabanı | İlk açılış | Listeler boş, sayaç 0, özet "Not yok" |
| Seçim yok | Form temizleme | Güncelle/Sil uyarı verir |
| Seçim var | Satır tıklama | Form dolar, işlemler aktif |
| Kayıt başarılı | Ekle/Güncelle | Durum çubuğu + liste yenilenir |
| Hata | Geçersiz girdi | Hata kutusu, form korunur |
| Rapor kaydedildi | Dışa aktar | Bilgi kutusu + durum çubuğu |

# 7. Dış Arayüz Tasarımı

## 7.1 Komut Satırı Arayüzü

| Komut | Etki |
| --- | --- |
| `python main.py` | Varsayılan `data/notlar.db` ile açılır |
| `python main.py --demo` | Eksik demo verileri ekleyip açar |
| `python main.py --db baska.db` | Belirtilen SQLite dosyasını kullanır |
| `python main.py --version` | Sürümü yazıp çıkar |
| `python main.py --help` | Kullanım bilgisi |

## 7.2 Dosya Sistemi Arayüzü

| Yol | Amaç | Oluşturma |
| --- | --- | --- |
| `data/notlar.db` | Varsayılan veritabanı | İlk açılışta |
| `cikti/` | PDF/CSV varsayılan klasörü | Dışa aktarmada |
| `assets/app_icon.png` / `.ico` | Uygulama ikonu | Depoda hazır |
| `docs/` | Doküman ve diyagramlar | Depoda hazır |

Dosya adları kullanıcı tarafından seçilir; varsayılan adlar tarih ve öğrenci numarası içerir.

## 7.3 Veritabanı Arayüzü

- SQLite 3, dosya tabanlı; sunucu yok.
- Bağlantı `sqlite3.connect(path)` ile açılır.
- `row_factory = sqlite3.Row` ile sütun adına erişim sağlanır.
- Tüm yazma işlemleri `cursor()` bağlam yöneticisi üzerinden yapılır.
- Şema `CREATE TABLE IF NOT EXISTS` ile her açılışta doğrulanır.

## 7.4 PDF Arayüzü

- `fpdf2` ile A4 dikey.
- Başlık: rapor adı + uygulama adı + tarih.
- Alt bilgi: `Sayfa X / Y`.
- Tablo: açık mavi başlık, zebra satır, 8–9 pt.
- Unicode font: Arial → Segoe UI → DejaVu → Liberation → Helvetica.
- Font bulunamazsa Türkçe karakterler latin-1 karşılıklarına çevrilir (kayıp kabul edilebilir, çökme yok).

![Sınıf raporu PDF çıktısı](../cikti-pdf.png)
<p class="caption">Şekil 7.1 — Sınıf raporu PDF'inin ilk sayfası (A4, fpdf2)</p>

## 7.5 CSV Arayüzü

- Ayırıcı `;`, kodlama `utf-8-sig`.
- İlk satırlar anahtar-değer; ardından boş satır ve tablo başlığı.
- Excel'de çift tıkla açılabilir.

![Sınıf raporu CSV çıktısı](../cikti-csv.png)
<p class="caption">Şekil 7.2 — Sınıf raporu CSV'sinin tablo görünümü (Excel uyumlu)</p>

## 7.6 İşletim Sistemi Entegrasyonu

- Windows'ta `os.startfile`, macOS'ta `open`, Linux'ta `xdg-open` ile çıktı klasörü açılır.
- Pencere kapatma olayı veritabanı bağlantısını kapatır.
- Yol birleştirme `pathlib.Path` ile yapılır; platform bağımsızdır.

# 8. Güvenlik ve Performans Tasarımı

## 8.1 Güvenlik

| Tehdit | Etki | Önlem |
| --- | --- | --- |
| SQL enjeksiyonu | Veri sızıntısı/bozulması | Tüm sorgularda parametre (`?`) |
| Geçersiz girdi | Bozuk veri, çökme | Servis doğrulaması + DB CHECK |
| Yetkisiz erişim | Veri gizliliği | Rol tabanlı giriş; öğrenci yalnızca kendi verisini ve mesajlarını görür |
| Parola sızıntısı | Hesap ele geçirme | PBKDF2-SHA256, 200 000 tur, hesap başına tuz; sabit zamanlı karşılaştırma |
| Kullanıcı adı tahmini | Hedefli saldırı | Aynı hata mesajı; bilinmeyen kullanıcıda da özet hesaplanır |
| Formül enjeksiyonu | Excel'de komut çalışması | CSV ve xlsx hücrelerinde önek kaçışı |
| Kapanmış dönemde değişiklik | Not tutarsızlığı | Servis kontrolü + veritabanı tetikleyicisi |
| Açıklı bağımlılık | Tedarik zinciri riski | CI'da `pip-audit`; statik analiz `bandit` |
| Veri kaybı | Kayıt kaybı | SQLite backup API, cascade bütünlüğü |
| Hatalı silme | Geri alınamaz kayıp | Onay kutusu + açıklama |
| Dosya yolu sorunu | Yazma hatası | `Path`, hedef klasör oluşturma, `OSError` yakalama |
| Ağ saldırısı | - | Uygulama ağ bağlantısı kurmaz |

Güvenlik kontrol listesi, bandit bulguları ve yapılan düzeltmeler `docs/guvenlik_performans_uat.md` dosyasındadır.

## 8.2 Performans

Ölçümler `tools/benchmark.py` ile 1.000 öğrenci, 20.000 not ve 70.000 yoklama satırı üzerinde alınmıştır (Python 3.12, Windows 11):

| İşlem | Karmaşıklık | Ölçülen süre |
| --- | --- | --- |
| Öğrenci arama | O(n) (LIKE) | 0,001 sn |
| Karne hesabı | O(k × d) | 0,001 sn |
| Ders çizelgesi | O(öğrenci × not) | 0,014 sn |
| Sınıf özeti | O(n × k) | 0,27 sn |
| Sınıf PDF | O(n) | 0,65 sn |
| Sınıf Excel | O(n × d) | 1,09 sn |

5.000 öğrencide süreler doğrusal olarak yaklaşık beş katına çıkar (Excel 5,6 sn).

**Tasarım önlemleri**

- Yabancı anahtar alanlarında indeks.
- Raporlarda yalnızca gerekli sütunların seçilmesi.
- Ağır hesaplamanın saf fonksiyonlarda tutulması (kolay ölçüm).
- Arayüzde gereksiz yenileme yapılmaması; `notify_change` tek noktadan yeniler.
- Büyük veri için ileride sayfalama ve arka plan iş parçacığı planlanmıştır.

## 8.3 Güvenilirlik

- Boş veritabanı, eksik tablo ve geçersiz kayıt durumları test edilir.
- Transaction rollback testi (`TC-DB-06`) hata sonrası verinin korunduğunu doğrular.
- Font bulunamazsa PDF üretimi çökmez; latin-1 fallback devreye girer.
- Rapor hedef klasörü yoksa oluşturulur.
- Kullanıcı onayı olmadan silme yapılmaz.

# 9. Kısıtlar

## 9.1 Teknik Kısıtlar

| Kısıt | Etki | Azaltma |
| --- | --- | --- |
| SQLite tek yazıcı | Eşzamanlı yazma sınırlı | Uygulama tek bilgisayarda kullanılır; işlemler kısa transaction'lardır |
| Tkinter görünümü | Platforma göre küçük farklar | `clam` teması, sabit font |
| PDF fontları | Türkçe için sistem fontu gerekir | Font çözümleme zinciri + fallback |
| Python 3.11+ | Eski sürümlerde çalışmaz | README'de açık gereksinim; CI 3.11-3.13 |
| Ağ yok | Bulut senkronizasyonu yok | Yerel yedekleme |

## 9.2 Proje Kısıtları

- Ekip 3 öğrencidir; özellikler 8 haftalık Kanban planına göre önceliklendirilmiştir.
- Teslim süresi tek dönemdir; özellikler Must/Should/Could olarak önceliklendirilmiştir.
- Kaynak kod GitHub'da tutulur; teslim paketi ayrıca zip olarak verilir.
- Arayüz otomatik testleri CI'da Linux üzerinde `xvfb` sanal ekranıyla, Windows'ta gerçek masaüstü oturumunda çalışır.

## 9.3 Varsayımlar

- Kullanıcı aynı anda tek uygulama örneği çalıştırır.
- Veritabanı yerel diskte ve yeterli boş alan vardır.
- Ders kredisi ve sınav ağırlığı makul aralıklardadır.
- Türkçe harf ölçeği kurumdan kuruma değişebilir; bu projede 60 geçme eşiği ve AA–FF ölçeği sabittir.

# 10. Tasarım Kararları

| ID | Karar | Alternatifler | Gerekçe | Sonuç |
| --- | --- | --- | --- | --- |
| ADR-01 | Tkinter masaüstü | Flask/web, PyQt | Ek kurulum yok, tek dosya çalışır | Hızlı prototip, sınırlı görsel esneklik |
| ADR-02 | SQLite | PostgreSQL, JSON dosyası | Sunucusuz, ACID, taşınabilir | Tek kullanıcı sınırı |
| ADR-03 | Katmanlı mimari | Tek dosya, MVC framework | Test edilebilirlik, net sorumluluk | Daha fazla dosya |
| ADR-04 | Saf `grading.py` | Servis içinde hesap | Hızlı, bağımsız test | Kural değişimi tek yerde |
| ADR-05 | Dataclass modeller | Sözlük, ORM | Hafif, tip güvenli | Elle eşleme (`from_row`) |
| ADR-06 | Hesaplanan değerleri saklamamak | Ortalama kolonu | Tutarlılık, kural değişimine dayanıklılık | Her okumada hesap |
| ADR-07 | `fpdf2` | reportlab, WeasyPrint | Hafif, Türkçe font desteği | PDF bağımlılığı |
| ADR-08 | CSV `;` + `utf-8-sig` | `,` + `utf-8` | Excel Türkçe uyumu | Bazı araçlarda ayar gerekir |
| ADR-09 | Parametreli SQL | ORM | Şeffaf, bağımlılıksız | SQL bilgisi gerekir |
| ADR-10 | Onaylı silme | Doğrudan silme | Veri kaybını azaltır | Ek tıklama |
| ADR-11 | PBKDF2 (stdlib `hashlib`) | bcrypt, argon2 | Ek bağımlılık yok, OWASP uyumlu tur sayısı | Yavaş giriş (~0,2 sn), bilerek |
| ADR-12 | Dönem kilidi hem serviste hem tetikleyicide | Yalnızca servis | Savunma derinliği; doğrudan SQL de engellenir | İki yerde kural |
| ADR-13 | Devamsızlık hafta bazında, sınır sabiti config'te | Saat bazında, ders başına sınır | Basit ve test edilebilir; kurum kuralı tek yerde değişir | Mazeretli devamsızlık yok |
| ADR-14 | Excel için `openpyxl` | xlsxwriter, CSV | Okuma-yazma, testlerde dosyayı geri okuyabilme | Ek bağımlılık |
| ADR-15 | Şema sürümleri `PRAGMA user_version` ile | Alembic | Bağımlılıksız, SQLite'a özgü | Elle yazılan geçişler |

# 11. Gelecek Çalışmalar

- Mazeretli devamsızlık (sağlık raporu) türleri,
- Bütünleme sınavı ve not itiraz süreci,
- FTS5 ile hızlı arama,
- Bulut yedekleme ve isteğe bağlı web portalı,
- Kurum bazlı harf ölçeği yapılandırması.

# 12. Ekler

## 12.1 Dosya–Sorumluluk Haritası

| Dosya | Satır (yaklaşık) | Sorumluluk |
| --- | --- | --- |
| `main.py` | 122 | CLI, açılış, demo/gerçek veritabanı seçimi |
| `app/config.py` | 41 | Sabitler, devamsızlık kuralları |
| `app/database.py` | 290 | Bağlantı, şema, sürüm geçişleri, transaction |
| `app/models.py` | 275 | Veri modelleri |
| `app/grading.py` | 81 | Saf hesaplama |
| `app/validators.py` | 128 | Doğrulama |
| `app/errors.py` | 25 | Hata türleri |
| `app/demo_data.py` | 403 | Demo veri |
| `app/services/student_service.py` | 135 | Öğrenci işlemleri |
| `app/services/course_service.py` | 132 | Ders işlemleri |
| `app/services/grade_service.py` | 394 | Not, karne, çizelge |
| `app/services/report_service.py` | 484 | PDF/CSV/Excel/önizleme |
| `app/services/excel_export.py` | 62 | xlsx yazımı |
| `app/services/auth_service.py` | 179 | Hesaplar ve giriş |
| `app/services/enrollment_service.py` | 66 | Ders kayıtları |
| `app/services/message_service.py` | 200 | Mesajlar |
| `app/services/semester_service.py` | 84 | Dönem kapanışı |
| `app/services/attendance_service.py` | 139 | Devamsızlık |
| `app/ui/app_window.py` | 391 | Ana pencere, oturum |
| `app/ui/grades_tab.py` | 806 | Not akışı, dönem kilidi düğmesi |
| `app/ui/attendance_tab.py` | 166 | Devamsızlık sekmesi |
| `app/ui/student_portal.py` | 495 | Öğrenci portalı |
| `app/ui/reports_tab.py` | 252 | Rapor sekmesi |
| `app/ui/login.py` | 259 | Giriş ve ilk kurulum |

## 12.2 Gereksinim–Tasarım Eşlemesi

| Gereksinim | Tasarım bileşeni | Doğrulama |
| --- | --- | --- |
| FR-01 – FR-08 | `StudentService`, `StudentsTab` | `tests/test_students.py` |
| FR-09 – FR-16 | `CourseService`, `CoursesTab` | `tests/test_courses.py` |
| FR-17 – FR-27 | `GradeService`, `GradesTab` | `tests/test_grades.py` |
| FR-28 – FR-35 | `grading.py` | `tests/test_grading.py` |
| FR-36 – FR-44 | `ReportService`, `ReportsTab` | `tests/test_reports.py` |
| FR-45 – FR-50 | `Database`, `demo_data.py`, `AppWindow` | `tests/test_database.py`, `test_demo_data.py` |
| FR-51 – FR-56 | `AuthService`, `LoginView`, `SetupView` | `test_auth.py`, `test_security.py` |
| FR-57 – FR-64 | `EnrollmentService`, `MessageService`, `StudentPortal` | `test_messages.py`, `test_gui.py` |
| FR-65 – FR-68 | `SemesterService`, tetikleyiciler, `GradesTab` | `test_semesters.py` |
| FR-69 – FR-73 | `AttendanceService`, `AttendanceTab` | `test_attendance.py` |
| FR-74 – FR-77 | `excel_export.py`, `ReportService` | `test_excel_export.py` |
| FR-78 – FR-84 | `DepartmentService`, `AuthService`, `departments_tab.py`, `login.py` | `test_registrar.py`, `test_gui.py` |
| FR-85 – FR-86 | `CourseService.for_teacher`, `GradeService.class_summary`, `ReportService`, `students_tab.py`, `courses_tab.py`, `app_window.py` | `test_teacher_scope.py`, `test_gui.py` |

## 12.3 Sözlük

| Terim | Açıklama |
| --- | --- |
| Katman | Aynı sorumluluğu paylaşan modül grubu |
| Saf fonksiyon | Yan etkisi olmayan, aynı girdiye aynı çıktıyı veren fonksiyon |
| Transaction | Geri alınabilir veritabanı işlem bloğu |
| Cascade | Üst kayıt silinince alt kayıtların da silinmesi |
| Idempotent | Aynı işlemin tekrar edilmesinin sonucu değiştirmemesi |
| Fallback | Birincil yöntem başarısızsa devreye giren yedek yöntem |
