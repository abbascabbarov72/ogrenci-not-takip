# Diyagramlar

Tüm diyagramlar [Mermaid](https://mermaid.js.org/) ile yazılmıştır. GitHub, GitLab ve
Mermaid eklentisi kurulu VS Code'da doğrudan görüntülenir. draw.io'da düzenlemek için
`docs/mermaid/` altındaki `.mmd` dosyalarını **Arrange → Insert → Advanced → Mermaid**
menüsünden içe aktarabilirsiniz.

## 1. ER Diyagramı

Veritabanı şeması ve ilişkiler:

```mermaid
erDiagram
    STUDENTS ||--o{ GRADES : "not alır"
    COURSES ||--o{ GRADES : "not içerir"
    STUDENTS ||--o{ ENROLLMENTS : "kayıt olur"
    COURSES ||--o{ ENROLLMENTS : "kayıt içerir"
    STUDENTS ||--o{ ATTENDANCE : "yoklama"
    COURSES ||--o{ ATTENDANCE : "haftalık"
    SEMESTERS ||--o{ COURSES : "dönem (ad)"
    STUDENTS |o--o| USERS : "portal hesabı"
    USERS ||--o{ COURSES : "sorumlu öğretmen"
    USERS ||--o{ MESSAGES : "gönderir"
    MESSAGES ||--o{ MESSAGE_RECIPIENTS : "alıcılar"
    USERS ||--o{ MESSAGE_RECIPIENTS : "alır"

    STUDENTS {
        INTEGER id PK
        TEXT student_no UK
        TEXT first_name
        TEXT last_name
        TEXT department
        TEXT email
        INTEGER class_year "1-6"
    }
    COURSES {
        INTEGER id PK
        TEXT code UK
        TEXT name
        INTEGER credit "1-10"
        TEXT semester
        INTEGER teacher_id FK
    }
    GRADES {
        INTEGER id PK
        INTEGER student_id FK
        INTEGER course_id FK
        TEXT exam_type "Vize, Final, Ödev, Proje"
        REAL score "0-100"
        REAL weight
        TEXT exam_date
    }
    ENROLLMENTS {
        INTEGER id PK
        INTEGER student_id FK
        INTEGER course_id FK
    }
    ATTENDANCE {
        INTEGER id PK
        INTEGER student_id FK
        INTEGER course_id FK
        INTEGER week "1-14"
        INTEGER present "0/1"
    }
    SEMESTERS {
        TEXT name PK
        INTEGER closed "0/1"
        TEXT closed_at
    }
    USERS {
        INTEGER id PK
        TEXT username UK
        TEXT password_hash "PBKDF2"
        TEXT role "teacher/student"
        INTEGER student_id FK
    }
    MESSAGES {
        INTEGER id PK
        INTEGER sender_id FK
        TEXT subject
        TEXT target_type
        INTEGER parent_id FK
    }
    MESSAGE_RECIPIENTS {
        INTEGER message_id FK
        INTEGER user_id FK
        TEXT read_at
    }
```

- Bir öğrenci çok sayıda nota, bir ders çok sayıda nota sahiptir.
- `(student_id, course_id, exam_type)` üçlüsü benzersizdir; aynı sınav türü iki kez girilemez.
- Silme işlemleri `ON DELETE CASCADE` ile notlara yansır.

## 2. Kullanım Durumu Diyagramı

```mermaid
flowchart LR
    isleri(("Öğrenci İşleri"))
    hoca(("Öğretim Görevlisi"))
    ogr(("Öğrenci"))

    subgraph sistem["Öğrenci Not Takip Sistemi"]
        uc1["Öğrenci ekle / güncelle / sil"]
        uc2["Bölüm ve ders tanımla"]
        uc3["Öğrenciyi derse kaydet"]
        uc4["PDF / CSV / Excel rapor al"]
        uc5["Not gir / güncelle / sil"]
        uc6["Yoklama al, dönemi kapat"]
        uc7["Mesajlaş"]
        uc8["Kendi notunu ve devamsızlığını gör"]
    end

    isleri --> uc1
    isleri --> uc2
    isleri --> uc3
    isleri --> uc4
    hoca -->|"kendi dersleri"| uc3
    hoca -->|"kendi dersleri"| uc4
    hoca --> uc5
    hoca --> uc6
    hoca --> uc7
    ogr --> uc7
    ogr --> uc8
```

## 3. Mimari Diyagram

Katmanlı mimari; bağımlılıklar tek yönlüdür (`ui → services → database`).

```mermaid
flowchart TB
    subgraph sunum["Sunum Katmanı - Tkinter (app/ui)"]
        l["Giriş / İlk kurulum"]
        t["Öğretmen paneli<br/>Dersler · Öğrenciler · Notlar<br/>Devamsızlık · Not Dökümü · Raporlar · Mesajlar"]
        p["Öğrenci portalı<br/>Derslerim · Notlarım · Not Ortalamam · Mesajlar"]
    end

    subgraph is["İş Katmanı - app/services"]
        a["AuthService"]
        s1["StudentService · CourseService<br/>EnrollmentService"]
        s3["GradeService"]
        se["SemesterService"]
        at["AttendanceService"]
        m["MessageService"]
        r["ReportService + excel_export"]
        g["grading.py<br/>saf hesaplama"]
        v["validators.py<br/>girdi doğrulama"]
    end

    db[("SQLite · şema sürüm 4<br/>tetikleyiciler + kısıtlar")]
    out["Çıktılar<br/>PDF (fpdf2) · CSV · Excel (openpyxl)"]
    test["pytest · GUI (xvfb) · flake8 · pylint · bandit · pip-audit"]

    l --> a
    t --> s1
    t --> s3
    t --> se
    t --> at
    t --> r
    t --> m
    p --> s3
    p --> at
    p --> m

    s3 --> se
    s3 --> at
    at --> se
    s3 --> g
    r --> s3
    r --> out
    s1 --> v
    s3 --> v
    a --> v

    a --> db
    s1 --> db
    s3 --> db
    se --> db
    at --> db
    m --> db

    test -.->|"doğrular"| is
```

## 4. Not Girişi Sıra Diyagramı

```mermaid
sequenceDiagram
    autonumber
    actor H as Kullanıcı
    participant UI as GradesTab
    participant S as GradeService
    participant V as validators
    participant DB as SQLite

    H->>UI: Öğrenci, ders, sınav türü, puan ve ağırlık girer
    UI->>S: add(student_id, course_id, exam_type, score, weight, date)
    S->>S: Öğrenci ve ders var mı?
    S->>V: parse_decimal / parse_date
    V-->>S: Doğrulanmış değerler
    alt Aynı sınav türü zaten var
        S-->>UI: ValidationError
        UI-->>H: Hata mesajı gösterilir
    else Kayıt uygun
        S->>DB: INSERT INTO grades
        DB-->>S: grade_id
        S-->>UI: Grade nesnesi
        UI->>UI: Notları ve özeti yenile
        UI-->>H: "Not eklendi" + güncel GNO
    end
```

## 5. Not Hesaplama Akışı

```mermaid
flowchart LR
    a["Ham notlar<br/>(puan, ağırlık)"] --> b["Ders ağırlıklı ortalaması<br/>Σ(puan×ağırlık) / Σağırlık"]
    b --> c["Harf notu ve katsayı<br/>AA ... FF"]
    c --> d["GNO<br/>Σ(katsayı×kredi) / Σkredi"]
    b --> e{"Ortalama ≥ 60?"}
    e -->|"Evet"| f["Ders: Geçti"]
    e -->|"Hayır"| g["Ders: Kaldı"]
    c --> h["Karne / PDF / CSV"]
    d --> h
```

## Katman Sorumlulukları

| Katman | Dosyalar | Sorumluluk |
| --- | --- | --- |
| Sunum | `app/ui/*` | Widget'lar, kullanıcı etkileşimi, hata mesajları |
| İş | `app/services/*`, `app/grading.py`, `app/validators.py` | İş kuralları, doğrulama, hesaplama, rapor üretimi |
| Veri | `app/database.py`, `app/models.py` | Bağlantı, şema, transaction, satır modelleri |
| Altyapı | `app/config.py`, `app/errors.py`, `app/demo_data.py` | Sabitler, hata türleri, demo veri |

## Renk / Biçim Notları

- Diyagramlarda Türkçe karakterler doğrudan kullanılabilir.
- draw.io içe aktarımında Mermaid'in desteklemediği özel biçimlendirmeler (gölge, ikon)
  kaybolabilir; kutu ve oklar korunur.
