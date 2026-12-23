# AkademiPusula — Öğrenci Not Takip Sistemi

[![CI](https://github.com/salem1213345/ogrenci-not-takip/actions/workflows/ci.yml/badge.svg)](https://github.com/salem1213345/ogrenci-not-takip/actions/workflows/ci.yml)

> Arapça sürüm: [README.ar.md](README.ar.md)

Python + Tkinter + SQLite ile geliştirilmiş, ek veritabanı sunucusu gerektirmeyen masaüstü
uygulaması. Öğrenci ve ders kayıtlarını yönetir, ağırlıklı ortalamaya göre harf notu ve GNO
hesaplar, haftalık devamsızlığı izler, dönem sonunda notları kilitler ve PDF/CSV/Excel rapor
üretir. Arayüz; lacivert öğretmen paneli ve turkuaz öğrenci portalı
olmak üzere iki rol görünümü sunar.

![Giriş ve rol seçimi](docs/ekran-giris.png)

![Öğretmen ana sayfası](docs/ekran-ogretmen-ana.png)

![Öğrenci ana sayfası](docs/ekran-ogrenci-ana.png)

## Özellikler

- **Rol görünümleri:** giriş ekranında "Kullanıcı Grubu" seçimi (Öğrenci / Öğretmen / Öğrenci İşleri); üst menülü
  öğretmen paneli, sol kenar çubuklu öğrenci portalı ve Öğrenci İşleri paneli.
- **Öğrenci İşleri (v2.1):** öğrenci ekleme/silme/düzenleme, bölüm tanımlama (Bölümler ekranı),
  ders tanımlama, öğrenciyi derse kaydetme (Ders Kayıtları ekranı) ve raporlar; not ve yoklama girişi öğretmende kalır.
- **Öğretmen kapsamı:** öğretmen yalnızca sorumlusu olduğu dersleri, o derslerin öğrencilerini
  ve raporlarını görür; öğrenci ekleyemez / silemez, ders tanımlayamaz (bunlar Öğrenci İşleri'nde).
- **Öğrenci yönetimi:** ekleme ve silme (Öğrenci İşleri), güncelleme, numara/ad/bölüm/e-posta ile arama.
- **Ders yönetimi:** ders kodu, ad, kredi, öğretim görevlisi ve dönem bilgisi.
- **Not yönetimi:** Vize, Final, Ödev ve Proje notları; her sınav türü için varsayılan ağırlık.
- **Otomatik hesaplama:** ders bazlı ağırlıklı ortalama, harf notu, geçme durumu ve kredi
  ağırlıklı GNO.
- **Raporlar:** öğrenci karnesi ve sınıf özeti; ekranda önizleme, PDF, CSV ve **Excel (xlsx)** çıktısı.
- **Dönem kapanışı (v2.1):** not ekranında dönem filtresi; **Dönemi Kapat** sonrası o dönemin
  notları ve yoklamaları değiştirilemez (servis + veritabanı tetikleyicisi).
- **Devamsızlık (v2.1):** 14 haftalık yoklama; 4 haftadan fazla devamsız öğrenci otomatik
  **DZ (Devamsızlıktan Kaldı)** olur; öğrenci portalında "x / 4 hafta" görünür.
- **Ek ekranlar:** öğretmen ana sayfası, not dökümü, mesajlar; öğrenci not ortalaması,
  ofis saatleri ve mesajlar.
- **Veri güvenliği:** SQLite yabancı anahtar kısıtları, silme işlemlerinde otomatik cascade,
  menüden veritabanı yedeği alma.
- **Demo veri:** ayrı demo veritabanında 4 öğretmen, 30 öğrenci, 8 ders, notlar, mesajlar ve yoklama.
- **Test ve kalite:** 371 pytest testi (GUI testleri dahil), iş katmanında %100 kapsam,
  `flake8`, `pylint`, `bandit`, `pip-audit`; Windows + Linux × Python 3.11-3.13 CI matrisi.

![Notlar sekmesi](docs/ekran-notlar.png)

## Hızlı Başlangıç

Gereksinim: **Python 3.11+** (CI'da 3.11, 3.12 ve 3.13 ile test edilir). Tkinter, Python
ile birlikte gelir; ayrıca kurulum gerekmez.

```powershell
cd ogrenci-not-takip
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python main.py --demo
```

Windows'ta sanal ortam olmadan hızlı deneme:

```powershell
python -m pip install -r requirements.txt
python main.py --demo
```

Windows'ta en kolay yol: zip'i bir klasöre çıkarıp `BASLAT.bat` dosyasına çift tıklamak. Gerekli
paketleri ilk açılışta kendisi kurar ve demo veritabanını açar. Zip'in içinden (WinRAR penceresinden)
çalıştırmayın. `calistir.bat` ise gerçek (boş) veritabanını açar.

### Komut satırı seçenekleri

| Komut | Açıklama |
| --- | --- |
| `python main.py` | Seçeneksiz (VS Code ▶ düğmesi dahil): demo veritabanı (`data/demo.db`); hesaplar aşağıdaki tabloda |
| `python main.py --real` | Gerçek veritabanı (`data/notlar.db`) ile açılır |
| `python main.py --demo --db data/demo.db` | Ayrı demo veritabanını açar; boşsa doldurur, doluysa **korur** |
| `python main.py --demo --db data/demo.db --reset-demo` | Demo veritabanını silip örnek verilerle yeniden oluşturur |
| `python main.py --demo` | `--demo --db data/demo.db` ile aynı |
| `python main.py --db baska.db` | Farklı bir SQLite dosyası kullanır |
| `python main.py --version` | Sürüm bilgisini yazar |

### Hesaplar ve giriş (sürüm 2.0)

- Giriş gerçek hesaplarla yapılır; parolalar PBKDF2-SHA256 ile özetlenerek saklanır.
- Gerçek veritabanında hiç öğretmen hesabı yoksa ilk açılışta **İlk Kurulum** ekranı
  ilk öğretmen hesabını oluşturur; sorumlusu atanmamış mevcut dersler bu hesaba atanır.
- Öğrenci hesapları **Öğrenciler** ekranındaki **Hesap Oluştur / Şifre Sıfırla** ile açılır;
  kullanıcı adı öğrenci numarasıdır. Diğer öğretmenler **Hesap → Öğretmen Hesabı Ekle**,
  Öğrenci İşleri personeli **Hesap → Öğrenci İşleri Hesabı Ekle** ile eklenir.
- Girişte hesap türü seçilir; hesap başka türdeyse giriş reddedilir ve doğru tür söylenir
  (yalnızca şifre doğruysa).
- `--demo`, gerçek veritabanına (`data/notlar.db`) veya gerçek veri içeren başka bir dosyaya
  asla yüklenmez.

Demo veritabanı (`data/demo.db`): 4 öğretmen, 2 sınıf düzeyinde 30 öğrenci
(2. sınıf: 2025-Güz, 3. sınıf: 2026-Bahar), 8 ders, her kayıt için vize/final/ödev notları
(birkaçı eksik) ve yaklaşık 40 mesaj (okunmuş ve okunmamış). Demo hesapları basit şifre
kullanır; gerçek hesaplarda şifre kuralı geçerlidir.

| Rol | Kullanıcı adı | Şifre |
| --- | --- | --- |
| Öğretmen | `ogretmen1`, `ogretmen2`, `ogretmen3`, `ogretmen4` | `1234` |
| Öğrenci | `ogrenci1` … `ogrenci30` | `1234` |
| Öğrenci İşleri | `ogrenciisleri` | `1234` |

### Veritabanı sürüm geçişi

Eski bir veritabanı açıldığında eksik şema sürümleri sırayla uygulanır (güncel sürüm 4).
Sürüm 3 `semesters` tablosunu ve dönem kilidi tetikleyicilerini, sürüm 4 `attendance`
tablosunu ekler. Sürüm 1'den 2'ye geçişte:
`users`, `enrollments`, `messages`, `message_recipients`, `meta` tabloları ve
`students.class_year`, `courses.teacher_id` sütunları eklenir; mevcut satırlar korunur ve
notu olan öğrenciler ilgili derslere kayıtlı sayılır. Güncellemeden önce dosyanın kopyası
aynı klasöre `<ad>.v<sürüm>-yedek.db` olarak alınır.

Veritabanı ve çıktı klasörleri ilk çalıştırmada otomatik oluşturulur:

- `data/notlar.db` — SQLite veritabanı
- `cikti/` — PDF/CSV/Excel raporlarının varsayılan kayıt yeri

## Kullanım Akışı

0. Açılışta **Kullanıcı Grubu**'nu (Öğrenci, Öğretmen, Öğrenci İşleri) seçin, kullanıcı
   adınızı ve şifrenizi girin.
1. **Öğrenci İşleri → Öğrenciler** ekranından öğrenci ekleyin (öğrenci numarası benzersizdir),
   **Ders Kayıtları** ekranından derse kaydedin.
2. Yine Öğrenci İşleri'nde **Dersler** ekranından ders tanımlayıp sorumlu öğretmeni atayın; kredi 1-10 arasında tam sayı olmalıdır.
3. **Notlar** sekmesinde öğrenci ve dersi seçip sınav türünü, puanı ve ağırlığı girin.
   Ağırlık boş bırakılırsa sınav türünün varsayılan ağırlığı kullanılır.
4. Aynı öğrenci + ders + sınav türü için ikinci kez not girilemez; mevcut kaydı
   **Güncelle** ile değiştirin.
5. **Devamsızlık** sekmesinde ders ve haftayı seçin; gelmeyenleri çift tıklayıp
   **Yoklamayı Kaydet**'e basın. Sınırı aşanlar kırmızı görünür.
6. **Raporlar** sekmesinde önizlemeyi görüntüleyip PDF, CSV veya Excel olarak kaydedin.
7. Dönem bitince **Notlar** sekmesinde dönemi seçip **Dönemi Kapat**'a basın.

Ayrıntılı anlatım: [docs/Kullanim_Kilavuzu.md](docs/Kullanim_Kilavuzu.md).

## Not Hesaplama Kuralları

Ders ortalaması, girilen notların ağırlıklarına göre hesaplanır:

```
Ağırlıklı ortalama = Σ(puan × ağırlık) / Σ(ağırlık)
```

Varsayılan ağırlıklar:

| Sınav türü | Varsayılan ağırlık |
| --- | --- |
| Vize | 40 |
| Final | 60 |
| Ödev | 20 |
| Proje | 30 |

Harf notu ve katsayılar:

| Puan aralığı | Harf | Katsayı | Durum |
| --- | --- | --- | --- |
| 90 - 100 | AA | 4.00 | Geçti |
| 85 - 89.99 | BA | 3.50 | Geçti |
| 80 - 84.99 | BB | 3.00 | Geçti |
| 75 - 79.99 | CB | 2.50 | Geçti |
| 70 - 74.99 | CC | 2.00 | Geçti |
| 65 - 69.99 | DC | 1.50 | Geçti |
| 60 - 64.99 | DD | 1.00 | Geçti |
| 50 - 59.99 | FD | 0.50 | Kaldı |
| 0 - 49.99 | FF | 0.00 | Kaldı |

- Geçme eşiği **60 puandır** (DD ve üzeri).
- GNO, derslerin katsayıları krediyle ağırlıklandırılarak hesaplanır:

```
GNO = Σ(harf katsayısı × ders kredisi) / Σ(ders kredisi)
```

- Notu girilmemiş dersler ortalamaya ve GNO'ya dahil edilmez.
- Bir dersten kalındığında öğrencinin genel durumu **Kaldı** görünür.
- Devamsızlık sınırı dönemin %30'udur: 14 haftada en fazla **4 hafta**. 5. devamsız haftada
  ders notu ne olursa olsun harf **DZ**, katsayı **0.00** olur.

> Örnek: Vize 80 (ağırlık 40) ve Final 60 (ağırlık 60) → ortalama 68.00 → DC → Geçti.

## Proje Yapısı

```
ogrenci-not-takip/
├── main.py                     # Giriş noktası (argparse, DB açılışı, Tk penceresi)
├── BASLAT.bat                  # Çift tıkla kur ve demo veritabanıyla aç
├── calistir.bat                # Çift tıkla gerçek veritabanıyla aç
├── requirements.txt            # Çalışma zamanı: fpdf2, openpyxl
├── requirements-dev.txt        # Test ve kalite araçları
├── pytest.ini, .flake8, .pylintrc, .coveragerc, .coveragerc-ui
├── CHANGELOG.md                # Sürüm notları
├── app/
│   ├── config.py               # Sabitler, ağırlıklar, devamsızlık kuralları
│   ├── database.py             # SQLite bağlantısı, şema sürümleri (1-4), tetikleyiciler
│   ├── models.py               # Student, Course, Grade, Semester, AttendanceRow...
│   ├── grading.py              # Saf hesaplama fonksiyonları (ağırlıklı ortalama, GNO)
│   ├── validators.py           # Girdi doğrulama ve ayrıştırma
│   ├── errors.py, demo_data.py
│   ├── services/
│   │   ├── student_service.py, course_service.py, enrollment_service.py
│   │   ├── grade_service.py    # Not CRUD, karne (DZ dahil), sınıf özeti
│   │   ├── auth_service.py     # Hesaplar, PBKDF2, giriş
│   │   ├── message_service.py  # Mesajlaşma
│   │   ├── semester_service.py # Dönem kapanışı
│   │   ├── attendance_service.py # Yoklama ve devamsızlık sınırı
│   │   ├── report_service.py   # PDF, CSV ve Excel raporları
│   │   └── excel_export.py     # xlsx yazımı, formül enjeksiyonu koruması
│   └── ui/                     # Tkinter ekranları (giriş, öğretmen paneli, portal,
│                               # notlar, devamsızlık, raporlar, mesajlar)
├── tests/                      # 371 pytest testi (GUI, güvenlik, performans dahil)
├── tools/                      # benchmark.py, doküman/diyagram/ekran görüntüsü betikleri
├── docs/
│   ├── src/                    # Doküman kaynakları (Markdown + Project_Definition.txt)
│   ├── deliverables/           # Teslim PDF'leri
│   ├── Kullanim_Kilavuzu.md    # Kurulum ve kullanım kılavuzu
│   ├── kalite.md               # Ölçülen kalite metrikleri
│   ├── guvenlik_performans_uat.md # Güvenlik, performans ve UAT
│   ├── diagrams.md, mermaid/, diagrams/  # Diyagramlar
│   └── ekran-*.png             # Arayüz ekran görüntüleri
└── .github/workflows/ci.yml    # Test matrisi + flake8/pylint/bandit/pip-audit
```

Katmanlar arası bağımlılık tek yönlüdür: `ui → services → database`. Hesaplama kuralları
(`grading.py`) veritabanından bağımsız saf fonksiyonlardır; bu sayede hızlı ve güvenilir
şekilde test edilir.

## Veritabanı Şeması

| Tablo | Amaç |
| --- | --- |
| `students` | Öğrenci kayıtları (`student_no` benzersiz, `class_year`) |
| `courses` | Dersler (`code` benzersiz, kredi 1-10, `semester`, `teacher_id`) |
| `grades` | Notlar; `(student_id, course_id, exam_type)` benzersiz |
| `users` | Öğretmen / öğrenci / Öğrenci İşleri hesapları, PBKDF2 parola özeti |
| `enrollments` | Öğrenci–ders kayıtları |
| `messages`, `message_recipients` | Mesajlar ve okunma bilgisi |
| `semesters` | Dönem açık/kapalı durumu (sürüm 3) |
| `attendance` | Haftalık yoklama, hafta 1-14 (sürüm 4) |
| `departments` | Tanımlı bölümler (sürüm 5) |
| `meta` | Demo işareti gibi ayarlar |

- Silmeler `ON DELETE CASCADE` ile alt kayıtlara yansır; `PRAGMA foreign_keys = ON` her
  bağlantıda etkinleştirilir.
- Kapalı dönem derslerinde not/yoklama değişikliğini tetikleyiciler de engeller.

ER diyagramı ve diğerleri: [docs/diagrams.md](docs/diagrams.md)

## Testler ve Kod Kalitesi

```powershell
python -m pytest -q
python -m pytest --cov=app --cov-report=term-missing
python -m flake8 app tests main.py tools
python -m pylint app main.py
```

Ölçülen sonuçlar (20.12.2026, Python 3.12 / Windows 11):

| Metrik | Sonuç |
| --- | --- |
| pytest | **371 geçti** |
| Kapsam (iş katmanı, `app/ui` hariç) | **%100** (CI eşiği %98) |
| Arayüz kapsamı (GUI testleri) | **%81** |
| flake8 | **0 uyarı** (satır ≤ 100, karmaşıklık ≤ 12) |
| pylint | **10.00 / 10** |
| bandit / pip-audit | **0 bulgu** / 1 açık: Pillow CVE-2026-137940 (düzeltilmiş sürüm bekleniyor) |
| Performans | 1.000 öğrencide sınıf PDF 0,65 sn, Excel 1,09 sn |

Ayrıntılar: [docs/kalite.md](docs/kalite.md) ve
[docs/guvenlik_performans_uat.md](docs/guvenlik_performans_uat.md).

## Teslim Dokümanları

Beş teslim dokümanı `docs/deliverables/` altındadır:

| Dosya | İçerik | Sayfa |
| --- | --- | --- |
| [`Project_Definition.txt`](docs/deliverables/Project_Definition.txt) | Proje tanımı, konu, amaç, araçlar | - |
| [`Coding_Standards.pdf`](docs/deliverables/Coding_Standards.pdf) | Kodlama ve kalite standartları | 13 |
| [`Requirement_Spec_Doc.pdf`](docs/deliverables/Requirement_Spec_Doc.pdf) | 86 işlevsel + 24 işlevsel olmayan gereksinim, arayüz görüntüleri | 27 |
| [`Design_Doc.pdf`](docs/deliverables/Design_Doc.pdf) | Mimari, servisler, şema sürümleri, güvenlik/performans, 15 tasarım kararı | 33 |
| [`Test_Results_Doc.pdf`](docs/deliverables/Test_Results_Doc.pdf) | 371 test, kapsam, CI, hata günlüğü | 22 |

PDF'ler Markdown kaynaklarından üretilir. Yeniden üretmek için (Edge veya Chrome gerekir):

```powershell
python tools/build_docs.py
```

Ekran görüntüleri `python tools/make_screenshots.py` ile yeniden üretilebilir.

## PDF / CSV / Excel Çıktıları

- **PDF:** `fpdf2` ile A4 boyutunda, başlık/alt bilgi ve sayfa numarası içeren rapor.
  Türkçe karakterler için sistemde bulunan ilk Unicode font (Arial, Segoe UI, DejaVu,
  Liberation) kullanılır; font bulunamazsa metin latin-1 uyumlu hale getirilir.
- **CSV:** `csv` modülü, `;` ayırıcı ve `utf-8-sig` kodlama ile yazılır. Böylece Excel'de
  Türkçe karakterler bozulmadan açılır.
- **Excel:** `openpyxl` ile karne, sınıf raporu ("Sınıf Özeti" + "Ders Sonuçları") ve
  devamsızlık listesi. `=`, `+`, `-`, `@` ile başlayan hücreler düz metin yazılır.
- Dosya adı önerileri `karne_<ogrenci_no>_<tarih>.pdf` ve `sinif_raporu_<tarih>.csv`
  biçimindedir.

![Raporlar sekmesi](docs/ekran-raporlar.png)

## Diyagramlar

Mermaid kaynakları GitHub'da doğrudan görüntülenir:

- [ER diyagramı](docs/diagrams.md#1-er-diyagramı)
- [Kullanım durumu diyagramı](docs/diagrams.md#2-kullanım-durumu-diyagramı)
- [Mimari diyagram](docs/diagrams.md#3-mimari-diyagram)
- [Not girişi sıra diyagramı](docs/diagrams.md#4-not-girişi-sıra-diyagramı)
- [Not hesaplama akışı](docs/diagrams.md#5-not-hesaplama-akışı)

draw.io ile düzenlemek için `docs/mermaid/*.mmd` dosyalarını
**Arrange → Insert → Advanced → Mermaid** ile içe aktarabilirsiniz.

## Ekip

- Abbas Jabbarli
- Salem Abdssalam S Shwaya
- Mostafa Ayman Atta Khalil Hussein

Ders: **YZM6301 Yazılım Kalitesi**. Kanban panosu:
[GitHub Projects](https://github.com/users/salem1213345/projects/4).

## Sürüm Notları

Değişiklik geçmişi: [CHANGELOG.md](CHANGELOG.md). Güncel sürüm **2.1.0**.

## Lisans

Bu proje eğitim amaçlı geliştirilmiştir; dilediğiniz gibi kullanabilirsiniz.
