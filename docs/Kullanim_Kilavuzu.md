# Kullanım Kılavuzu — Öğrenci Not Takip Sistemi (AkademiPusula) 2.1

Bu kılavuz, uygulamanın kurulumunu ve öğretmen ile öğrenci rollerinin günlük kullanımını
adım adım anlatır.

## 1. Kurulum

### 1.1 Gereksinimler

| Öğe | Gereksinim |
| --- | --- |
| İşletim sistemi | Windows 10/11 veya Linux (masaüstü oturumu) |
| Python | 3.11, 3.12 veya 3.13 (kurulumda **Add python.exe to PATH** işaretlenmeli) |
| Disk | ~50 MB (sanal ortam dahil) |
| Ağ | Yalnızca kurulumda paket indirmek için |

Tkinter Python ile birlikte gelir. Linux'ta gerekirse `sudo apt install python3-tk`.

### 1.2 Adımlar (Windows)

1. Projeyi indirin: GitHub'da **Code → Download ZIP** veya
   `git clone https://github.com/salem1213345/ogrenci-not-takip.git`.
2. Klasörde PowerShell açın ve sanal ortamı kurun:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

3. Uygulamayı başlatın:

   | Amaç | Komut |
   | --- | --- |
   | Demo verilerle denemek | `BASLAT.bat` dosyasına çift tıklama (kurulumu da yapar) veya `python main.py --demo` |
   | Gerçek kullanım | `python main.py --real` veya `calistir.bat` dosyasına çift tıklama |

İlk açılışta `data/` ve `cikti/` klasörleri otomatik oluşturulur.

### 1.3 Sık karşılaşılan sorunlar

| Sorun | Çözüm |
| --- | --- |
| `BASLAT.bat` "zip'in icinden acildi" diyor | Zip'e sağ tıklayıp **Tümünü ayıkla** deyin, çıkan klasördeki `BASLAT.bat`'a çift tıklayın. |
| `python` tanınmıyor | Python'u PATH seçeneğiyle yeniden kurun veya `py` komutunu kullanın. |
| `Activate.ps1` çalışmıyor | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| PDF'te Türkçe karakter bozuk | Sistemde Arial, Segoe UI veya DejaVu Sans fontu olmalıdır. |
| Eski veritabanı açılınca uyarı | Normaldir: şema güncellenir, önce `<ad>.v<sürüm>-yedek.db` yedeği alınır. |

## 2. Giriş

![Giriş ekranı](ekran-giris.png)

- **İlk kurulum:** Gerçek veritabanında hiç öğretmen yoksa ilk öğretmen hesabı oluşturulur.
  Şifre en az 8 karakter olmalı, harf ve rakam içermelidir.
- **Kullanıcı Grubu:** Üstten **Öğrenci**, **Öğretmen** veya **Öğrenci İşleri** seçilir. Hesap
  başka bir türdeyse sistem hangi türü seçmeniz gerektiğini söyler. Caps Lock açıksa
  şifre alanının altında uyarı çıkar.
- **Demo hesapları:** `--demo` ile açıldığında `ogrenci1`, `ogretmen1` ve `ogrenciisleri`
  hesapları kullanılabilir (şifre `1234`). Giriş ekranında listelenmezler.
- **Şifre değiştirme:** Menü → **Hesap → Şifremi Değiştir...**

## 3. Öğretmen İşlemleri

![Öğretmen ana sayfası](ekran-ogretmen-ana.png)

### 3.1 Öğrenciler ve dersler

1. **Öğrenciler** sekmesinde yalnızca derslerinizi alan öğrenciler listelenir. Bilgilerini
   düzeltmek için listeden seçip **Güncelle**'ye basın.
2. Öğrencinin portal hesabı için listeden seçip **Hesap Oluştur** (veya **Şifre Sıfırla**)
   düğmesini kullanın; kullanıcı adı öğrenci numarasıdır.
3. **Dersler** sekmesinde yalnızca sorumlusu olduğunuz dersler listelenir. Dersleri
   Öğrenci İşleri tanımlar ve size atar.
4. Sistemde kayıtlı öğrencileri **Notlar** ekranındaki **Derse Ekle** ile dersinize kaydedin; not girilen öğrenci derse kendiliğinden kayıtlı sayılır.

Öğrenci **ekleme / silme** ve **ders tanımlama** yetkisi yalnızca Öğrenci İşleri'ndedir. İlk
kurulumda bunlar için **Hesap → Öğrenci İşleri Hesabı Ekle...** ile bir hesap açın. Not Dökümü ve Raporlar da yalnızca
sizin derslerinizi ve o derslerin öğrencilerini kapsar; "Ders Ortalaması" bu derslerden hesaplanır ve
dosyada "Kapsam" satırıyla belirtilir. Tam karneyi Öğrenci İşleri verir.

### 3.2 Not girişi

1. **Notlar** sekmesinde dönemi seçin, dersi çift tıklayarak açın.
2. Tabloda Vize, Final, Ödev ve Proje puanlarını (0-100) girip kaydedin. Tek bir hücre
   hatalıysa hiçbir not kaydedilmez.
3. Ortalama, harf notu ve durum anında güncellenir.

| Sınav | Varsayılan ağırlık |
| --- | --- |
| Vize | 40 |
| Final | 60 |
| Ödev | 20 |
| Proje | 30 |

Geçme notu 60'tır (DD). Harf ölçeği AA (90+) … FF (0-49).

### 3.3 Devamsızlık (yoklama)

![Devamsızlık ekranı](ekran-devamsizlik.png)

1. **Devamsızlık** sekmesinde dersi ve haftayı (1-14) seçin.
2. Gelmeyen öğrencinin satırına çift tıklayın veya **Boşluk** tuşuna basın
   ("Geldi" ↔ "Gelmedi").
3. **Yoklamayı Kaydet**'e basın. Aynı hafta yeniden kaydedilirse güncellenir.
4. Dönemin %30'undan fazlasına, yani **4 haftadan fazlasına** gelmeyen öğrenci kırmızı
   görünür ve dersten **DZ (Devamsızlıktan Kaldı)** alır. Notu ne olursa olsun katsayısı
   0.00 olur ve GNO'su buna göre hesaplanır.
5. **Excel'e Aktar** ile H1-H14 sütunlu devamsızlık listesi alınır.

### 3.4 Dönem sonu kapanışı

![Kapalı dönem](ekran-donem-kapali.png)

1. **Notlar** sekmesinde **Dönem** listesinden dönemi seçin.
2. **Dönemi Kapat**'a basıp onaylayın. Durum satırında "KAPALI (tarih)" görünür,
   ders listesinde dönem adının yanında "(kapalı)" yazar.
3. Kapalı dönemin derslerinde not ve yoklama eklenemez, değiştirilemez, silinemez.
   Raporlar ve Excel çıktıları alınmaya devam eder.
4. Düzeltme gerekirse **Dönemi Yeniden Aç** ile dönem açılır.

### 3.5 Raporlar

![Raporlar](ekran-raporlar.png)

| Rapor | PDF | CSV | Excel |
| --- | --- | --- | --- |
| Öğrenci karnesi | ✓ | ✓ | ✓ |
| Sınıf raporu | ✓ | ✓ | ✓ (Sınıf Özeti + Ders Sonuçları) |
| Devamsızlık listesi | - | - | ✓ |

Dosyalar varsayılan olarak `cikti/` klasörüne kaydedilir; **Çıktı Klasörünü Aç** ile açılır.

### 3.6 Mesajlar ve yedekleme

- **Mesajlar** sekmesinden derslerinize kayıtlı bir öğrenciye, bir sınıf düzeyine veya bir
  dersin tüm öğrencilerine mesaj gönderebilirsiniz.
- Menü → **Dosya → Veritabanını Yedekle...** ile veritabanının kopyasını alın. Geri yüklemek
  için uygulama kapalıyken yedek dosyayı `data/notlar.db` yerine kopyalayın.

## 4. Öğrenci İşlemleri

![Öğrenci portalı](ekran-ogrenci-ana.png)

| Ekran | İçerik |
| --- | --- |
| Ana Sayfa | Ders ve not durumu özeti |
| Derslerim | Kayıtlı dersler ve her ders için devamsızlık ("x / 4 hafta") |
| Notlarım | Sınav bazında notlar |
| Not Ortalamam | Ders ortalamaları, harf notları, GNO |
| Ofis Saatleri | Derslerin öğretmenleri; görüşme için Mesajlar'a yönlendirme |
| Mesajlar | Gelen mesajlar; derslerinin öğretmenlerine mesaj gönderme |

Öğrenci yalnızca kendi bilgilerini görür.

## 5. Öğrenci İşleri

![Bölümler ekranı](ekran-isleri-bolumler.png)

Öğrenci İşleri panelinde **Öğrenciler**, **Bölümler**, **Dersler**, **Ders Kayıtları** ve
**Raporlar** ekranları vardır. Not ve yoklama girişi yalnızca öğretmendedir.

- **Öğrenciler:** öğrenci ekleme, bilgilerini güncelleme, silme ve portal hesabı açma /
  şifre sıfırlama. Bölüm listesi tanımlı bölümlerden gelir.
- **Bölümler:** bölüm adı yazılıp **Ekle**. Listeden seçip ad değiştirilirse o bölümdeki
  öğrencilerin kaydı da güncellenir. Öğrencisi olan bölüm silinemez.
- **Dersler:** ders ekleme, güncelleme, silme ve sorumlu öğretmen atama. Ders kodu, ad, kredi
  (1-10) ve dönem girilir. Ders silinince notları da silinir.
- **Ders Kayıtları:** üstten ders seçilir. Solda derse kayıtlı, sağda kayıtlı olmayan
  öğrenciler listelenir. Sağdan öğrenci seçip **Derse Kaydet**, soldan seçip **Kayıttan
  Çıkar**. Ctrl/Shift ile birden fazla öğrenci seçilebilir; çift tıklama da derse kaydeder.
  Notu olan öğrenci dersten çıkarılamaz. Kaydedilen öğrenci öğretmenin Notlar ve
  Devamsızlık ekranlarında hemen görünür.

![Ders Kayıtları ekranı](ekran-isleri-kayitlar.png)
- **Hesaplar:** Menü → **Hesap → Öğretmen Hesabı Ekle / Öğrenci İşleri Hesabı Ekle**.

## 6. Sık Sorulan Sorular

**Bir öğrenciye aynı sınav türünden iki not girebilir miyim?**
Hayır. Mevcut notu güncelleyin.

**4 hafta devamsızlık yapan öğrenci kalır mı?**
Hayır. Sınır 4 haftadır; 5. devamsız haftada DZ olur.

**Dönemi yanlışlıkla kapattım.**
Aynı dönemi seçip **Dönemi Yeniden Aç**'a basın.

**Demo verileri gerçek veritabanıma karışır mı?**
Hayır. Demo ayrı dosyada (`data/demo.db`) tutulur; gerçek veri içeren veritabanına demo
yüklenmez.
