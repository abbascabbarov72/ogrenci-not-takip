# Güvenlik, Performans ve Kullanıcı Kabul Testleri (UAT)

Kapsam: GitHub #17 · Sürüm: 2.1.0 · Ölçüm tarihi: 20.12.2026

Bu doküman üç bölümden oluşur: güvenlik kontrol listesi ve bulgular, büyük veri
kümesiyle performans ölçümleri, kullanıcı kabul testi (UAT) senaryoları. En sonda
hata kaydı yer alır.

---

## 1. Güvenlik kontrol listesi

| Kod | Kontrol | Yöntem | Sonuç |
| --- | --- | --- | --- |
| GK-01 | SQL enjeksiyonu: tüm sorgular parametreli (`?`) | `tests/test_security.py` (4 saldırı metni × arama/giriş), bandit B608 | Geçti |
| GK-02 | Parolalar düz metin saklanmıyor; PBKDF2-SHA256, 200 000 tur, hesap başına 16 bayt tuz | Veritabanı satırı ve biçim kontrolü | Geçti |
| GK-03 | Kullanıcı adı tahmini: bilinmeyen kullanıcı ve hatalı parola aynı mesaj ve benzer süre | Mesaj eşitliği + süre karşılaştırması | Geçti |
| GK-04 | Yetkilendirme: öğrenci yalnızca kendisine gelen mesajı görür, öğretmen sayfalarını açamaz | Servis testi + GUI testi | Geçti |
| GK-05 | CSV/Excel formül enjeksiyonu (`=`, `+`, `-`, `@`) | Dışa aktarılan dosyada hücre kontrolü | Geçti |
| GK-06 | Veri bütünlüğü: CHECK / FOREIGN KEY / tetikleyici kısıtları servis atlansa da çalışıyor | Doğrudan SQL ile hatalı satır denemesi | Geçti |
| GK-07 | Kapatılmış dönemin notları değiştirilemiyor (servis + tetikleyici) | `tests/test_semesters.py` | Geçti |
| GK-08 | Gerçek hesaplarda parola politikası (8-128, harf+rakam, baş/son boşluk yok) | `tests/test_boundaries.py` | Geçti |
| GK-09 | Statik güvenlik analizi | `bandit -r app main.py` | 0 açık bulgu (aşağıya bakın) |
| GK-10 | Bağımlılık açıkları | `pip-audit -r requirements.txt -r requirements-dev.txt` | 1 açık: Pillow CVE-2026-137940 (düzeltilmiş sürüm bekleniyor) |
| GK-11 | Veritabanı güncellemesinden önce otomatik yedek | `tests/test_migration.py`, `tests/test_semesters.py` | Geçti |

### bandit bulguları ve yapılanlar

İlk taramada 12 bulgu çıktı (9 düşük, 3 orta). Hiçbiri gerçek bir açık değildi, ama
hepsi incelendi:

| Bulgu | Yer | Değerlendirme | Yapılan |
| --- | --- | --- | --- |
| B608 (orta) ×3 | `grade_service.teacher_stats` | f-string sabit bir koşul parçası ekliyordu; kullanıcı değeri zaten `?` ile gidiyordu | Sorgular tamamen sabit metne çevrildi |
| B607/B603 ×4 | `reports_tab._open_export_dir` | `xdg-open`/`open` kısmi yolla çağrılıyordu | `shutil.which` ile tam yol; kabuk yok, argüman uygulamanın kendi klasörü |
| B606, B404 | aynı yer | Windows'ta `os.startfile`, `subprocess` içe aktarımı | Gerekçeli `# nosec` |
| B105 | `demo_data.DEMO_PASSWORD = "1234"` | Bilerek basit; yalnızca ayrı demo veritabanında | Gerekçeli `# nosec` |
| B311 ×2 | `demo_data` `random.Random` | Tekrarlanabilir demo verisi, kriptografi değil | Gerekçeli `# nosec` |

Son durum: `bandit` 0 bulgu, `pip-audit` 1 bildirim (Pillow CVE-2026-137940: ImageMath'te
çökme; uygulama kodu Pillow'u doğrudan kullanmaz, düzeltilmiş sürüm bekleniyor). İki tarama da
CI'daki `quality` işinde her push'ta çalışır.

---

## 2. Performans ölçümleri

Komut: `python tools/benchmark.py <öğrenci sayısı>`. Ortam: Python 3.12.10, Windows 11,
Intel 11. nesil dizüstü işlemci. Her öğrenci 5 derse kayıtlı; kayıt başına 4 not ve 14
haftalık yoklama var.

| İşlem | 1 000 öğrenci (20 000 not, 70 000 yoklama) | 5 000 öğrenci (100 000 not, 350 000 yoklama) |
| --- | ---: | ---: |
| Tek öğrenci karnesi | 0,001 sn | 0,001 sn |
| Ders çizelgesi (bir ders) | 0,014 sn | 0,084 sn |
| Ders devamsızlık özeti | 0,006 sn | 0,034 sn |
| Sınıf özeti (tüm öğrenciler) | 0,27 sn | 1,36 sn |
| Sınıf raporu CSV | 0,27 sn | 1,40 sn |
| Sınıf raporu PDF | 0,65 sn | 2,91 sn |
| Sınıf raporu Excel (2 sayfa) | 1,09 sn | 5,59 sn |
| Öğrenci araması | 0,001 sn | 0,002 sn |

Değerlendirme:

- Süreler öğrenci sayısıyla doğrusal artıyor. Hedeflenen ölçekte (bir bölüm, en fazla
  birkaç yüz öğrenci) tüm işlemler 1 saniyenin altında kalıyor.
- Excel raporu en yavaş işlem, çünkü karne hesabı her öğrenci için iki kez yapılıyor
  (özet sayfası ve ders sonuçları sayfası). 5 000 öğrencide bile 6 saniyenin altında
  kaldığı için şimdilik iyileştirme gerekmedi (HK-06).
- `tests/test_performance.py`, 300 öğrencilik veriyle geniş süre sınırlarını CI'da
  denetler.

---

## 3. Kullanıcı kabul testi (UAT)

Kabul testi **gerçek kullanıcılarla** yapılmalıdır: en az bir öğretim görevlisi ve bir
öğrenci. Aşağıdaki senaryolar, ekip üyelerinin katılımcıya uygulatması için
hazırlanmıştır. "Katılımcı sonucu" sütunları oturum sırasında doldurulmalıdır.

"Geliştirici ön testi" sütunu, senaryonun otomatik GUI testleriyle (`tests/test_gui.py`)
ve elle çalıştırılarak geliştirici tarafından denendiğini gösterir. Bu sütun gerçek
kullanıcı kabulünün yerine **geçmez**.

### 3.1 Öğretim görevlisi senaryoları

Hesap: demo veritabanında `ogretmen1` / `1234` (`python main.py --demo`).

| No | Senaryo | Beklenen sonuç | Geliştirici ön testi | Katılımcı sonucu (Geçti/Kaldı + not) |
| --- | --- | --- | --- | --- |
| UAT-T1 | Giriş yap, ana sayfadaki kartları incele | Ders, öğrenci, not sayıları ve ders ortalaması görünür | Geçti | |
| UAT-T2 | Öğrenciler ekranında bir öğrenciyi numarasıyla ara, e-postasını güncelle | Yalnızca kendi derslerini alan öğrenciler listelenir; değişiklik kaydedilir; Ekle ve Sil düğmeleri yoktur | Geçti | |
| UAT-T3 | Dersler ekranını aç | Yalnızca kendi dersleri listelenir; ders ekleme formu ve Sil düğmesi yoktur | Geçti | |
| UAT-T4 | Notlar > ders > öğrenci: Vize ve Final gir | Ortalama, harf notu ve durum anında güncellenir | Geçti | |
| UAT-T5 | Toplu not girişi ile bir sınav türünü tüm sınıfa gir | Geçersiz hücre işaretlenir, hiçbir şey yarım kaydedilmez | Geçti | |
| UAT-T6 | Devamsızlık sekmesinde bir haftanın yoklamasını kaydet | Devamsız hafta sayısı artar; 5. haftada öğrenci "Devamsızlıktan Kaldı" olur | Geçti | |
| UAT-T7 | Dönem seç, "Dönemi Kapat" | O dönemde not ve yoklama değiştirilemez; "Yeniden Aç" ile açılır | Geçti | |
| UAT-T8 | Raporlar: karne ve sınıf raporunu PDF, CSV ve Excel olarak kaydet | Dosyalar açılır, Türkçe karakterler doğru | Geçti | |
| UAT-T9 | Sınıfa duyuru mesajı gönder | Mesaj öğrencinin gelen kutusuna düşer | Geçti | |
| UAT-T10 | Çıkış yap | Giriş ekranına dönülür, önceki kullanıcının verisi görünmez | Geçti | |

### 3.2 Öğrenci senaryoları

Hesap: `ogrenci1` / `1234`.

| No | Senaryo | Beklenen sonuç | Geliştirici ön testi | Katılımcı sonucu (Geçti/Kaldı + not) |
| --- | --- | --- | --- | --- |
| UAT-S1 | Giriş yap, ana sayfayı incele | Yalnızca kendi dersleri ve GNO'su görünür | Geçti | |
| UAT-S2 | Notlarım, Derslerim ve Not Ortalamam ekranlarını incele | Sınav notları; derslerde devamsızlık (x / 4 hafta); ortalama, harf notu ve DZ durumu | Geçti | |
| UAT-S3 | Not Ortalamam ekranında GNO hesabını kontrol et | Kredi ağırlıklı GNO doğru | Geçti | |
| UAT-S4 | Dersin öğretmenine mesaj gönder, yanıtı oku | Mesaj gider; yanıt okunmamış olarak görünür | Geçti | |
| UAT-S5 | Kayıtlı olmadığı dersin öğretmenine yazmayı dene | Seçenek sunulmaz / hata | Geçti | |

### 3.3 Kullanılabilirlik anketi (katılımcı doldurur, 1 = kötü, 5 = çok iyi)

| Soru | Öğretim görevlisi | Öğrenci |
| --- | --- | --- |
| Aradığım işlemi kolayca buldum | | |
| Hata mesajları ne yapmam gerektiğini açıkça söyledi | | |
| Not girişi hızlıydı | | |
| Raporlar ihtiyacımı karşıladı | | |
| Genel memnuniyet | | |

Katılımcı bilgileri (ad, rol, tarih) ve gözlemler: _oturumdan sonra doldurulacak._

---

## 4. Hata kaydı

| No | Bulgu | Kaynak | Önem | Durum |
| --- | --- | --- | --- | --- |
| HK-01 | `teacher_stats` sorguları f-string ile kuruluyordu (B608) | bandit | Düşük | Düzeltildi |
| HK-02 | Klasör açma komutu kısmi yolla çağrılıyordu (B607) | bandit | Düşük | Düzeltildi |
| HK-03 | `GradeService.delete` içinde ulaşılamayan "bulunamadı" dalı | Kapsam raporu (#13) | Düşük | Düzeltildi |
| HK-04 | Klavye odağı gerektiren GUI testi, pencere yöneticisi olmayan sanal ekranda (xvfb) başarısız olabilir | CI hazırlığı (#15) | Düşük | Düzeltildi (odak yoksa o kontrol atlanır) |
| HK-05 | `test_ui_changes_survive_full_restart`, Windows'ta tüm takımla çalışırken bir kez Tk hatasıyla düştü, tek başına geçti | Yerel test | Düşük | İzleniyor (sonraki 6 çalıştırmada tekrarlanmadı) |
| HK-06 | Excel sınıf raporu karneyi öğrenci başına iki kez hesaplıyor | Performans ölçümü | Düşük | Ertelendi (5 000 öğrencide < 6 sn) |
| HK-07 | UAT oturumu henüz gerçek kullanıcılarla yapılmadı | #17 kabul kriteri | Orta | Açık: ekip tarafından yapılacak |
