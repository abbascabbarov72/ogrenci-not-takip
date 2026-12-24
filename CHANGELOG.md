# Sürüm Notları (CHANGELOG)

Biçim [Keep a Changelog](https://keepachangelog.com/tr-TR/1.1.0/) önerisine,
sürüm numaraları [Semantic Versioning](https://semver.org/lang/tr/) kurallarına uyar.

## [2.1.0] - 2026-12-20

### Eklendi
- **Öğrenci İşleri rolü:** girişte üçüncü hesap türü. Öğrenci ekleme, silme ve
  bilgilerini düzenleme, **Bölümler** ekranında bölüm tanımlama (ekle / yeniden adlandır /
  sil; öğrencisi olan bölüm silinemez), ders tanımlama, **Ders Kayıtları** ekranında
  öğrenciyi derse kaydetme / kayıttan çıkarma (çoklu seçim) ve raporlar. Not ve yoklama
  girişi öğretmende kalır. Şema sürüm 5 (`users.role` artık `registrar` de alır,
  `departments` tablosu). Demo hesabı: `ogrenciisleri` / `1234`.
- **Öğretmen yetkileri daraltıldı:** öğretmen öğrenci ekleyemez / silemez, ders ekleyemez /
  değiştiremez / silemez (Dersler ekranı salt listedir); Öğrenciler
  ekranında yalnızca derslerini alan öğrencileri görür. Dersler, Notlar, Devamsızlık,
  Not Dökümü, Raporlar ve Mesajlar'da yalnızca kendi derslerini görür. Öğretmenin aldığı
  raporlarda GNO yerine kendi derslerinden hesaplanan "Ders Ortalaması" yer alır ve
  çıktıya "Kapsam" satırı yazılır.
  Sorumlusu atanmamış dersi yalnızca Öğrenci İşleri görür ve atar.
- **Yeni giriş sayfası:** "Kullanıcı Grubu" seçimi (Öğrenci / Öğretmen / Öğrenci İşleri), seçilen
  türe göre yardım metni, yanlış türle girişte yol gösteren uyarı, Caps Lock uyarısı ve
  üç rolü tanıtan sol panel. Demo hesapları kutusu giriş sayfasından kaldırıldı.
- Uygulama açılınca penceresi en öne gelir; tam ekran bir editörden çalıştırıldığında
  arkada kalmaz.
- **Dönem bazlı filtreleme ve dönem sonu kapanışı (#14):** not ekranında dönem seçimi,
  **Dönemi Kapat / Dönemi Yeniden Aç** düğmesi. Kapalı dönemde not ve yoklama
  eklenemez, değiştirilemez, silinemez; kural hem serviste hem veritabanı
  tetikleyicilerinde uygulanır. Şema sürüm 3 (`semesters` tablosu).
- **Devamsızlık takibi (#16):** yeni **Devamsızlık** sekmesi, 14 haftalık yoklama.
  4 haftadan fazla devamsız öğrenci otomatik **DZ (Devamsızlıktan Kaldı)** olur;
  katsayı 0.00, GNO buna göre hesaplanır. Öğrenci portalında "x / 4 hafta".
  Şema sürüm 4 (`attendance` tablosu).
- **Excel (xlsx) dışa aktarma (#16):** öğrenci karnesi, sınıf raporu (iki sayfa) ve
  devamsızlık listesi. Formül enjeksiyonuna karşı hücre kaçışı.
- **Otomatik GUI testleri (#15):** `tests/test_gui.py`; Linux'ta `xvfb` ile CI'da çalışır.
- **Uçtan uca testler (#11):** `tests/test_integration.py`.
- **Sınır değer testleri (#13):** `tests/test_boundaries.py` (84 test).
- **Güvenlik ve performans (#17):** `tests/test_security.py`, `tools/benchmark.py`,
  `docs/guvenlik_performans_uat.md`.
- **Kullanım kılavuzu** (`docs/Kullanim_Kilavuzu.md`) ve proje sunumu (`docs/sunum/`).

### Değişti
- CI: Ubuntu + Windows × Python 3.11 / 3.12 / 3.13 matrisi, iş katmanı kapsam eşiği
  %98, ayrı kalite işi (flake8, pylint, bandit, pip-audit).
- İş katmanı kapsamı %96'dan **%100**'e çıktı; test sayısı 222'den **371**'e.
- Ana README Türkçe oldu; Arapça sürüm `README.ar.md`.
- Teslim dokümanları (SRS, Tasarım, Test, Kodlama Standartları) sürüm 2.1'e göre
  güncellendi (#10).

### Kaldırıldı
- Eski `src/` prototipi, `seed_demo.py` ve ona ait testler (#12).
- Depoya yanlışlıkla eklenmiş `ogrenci_not.db` ve `logs/app.log`.

### Güvenlik
- bandit bulguları giderildi: sabit SQL metinleri (B608), tam yolla süreç çağrısı (B607).
- Bağımlılıklar `pip-audit` ile tarandı; 22.12.2026'da yayımlanan Pillow
  CVE-2026-137940 için düzeltilmiş sürüm bekleniyor.

## [2.0.0] - 2026-11-26

### Eklendi
- Rol tabanlı giriş (öğretmen / öğrenci), ilk kurulum ekranı, PBKDF2 parola özeti.
- Ders kayıtları, toplu not girişi, öğrenci portalı, mesajlaşma.
- Otomatik şema geçişi (sürüm 1 → 2) ve geçiş öncesi yedek.
- Ayrı demo veritabanı (`data/demo.db`) ve demo hesapları.
- AkademiPusula arayüz teması.

### Değişti
- Python 3.11-3.13 uyumluluğu (ertelenmiş tip ek açıklamaları).

## [1.0.0] - 2026-11-04

### Eklendi
- Öğrenci, ders ve not yönetimi; ağırlıklı ortalama, harf notu ve GNO.
- PDF ve CSV raporları, veritabanı yedeği, demo veri.
- 106 test, flake8 ve pylint yapılandırması, GitHub Actions CI.
