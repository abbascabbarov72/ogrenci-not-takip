"""SQLite bağlantısı, şema yönetimi ve küçük yardımcı metotlar."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_no  TEXT    NOT NULL UNIQUE,
    first_name  TEXT    NOT NULL,
    last_name   TEXT    NOT NULL,
    department  TEXT    NOT NULL DEFAULT '',
    email       TEXT    NOT NULL DEFAULT '',
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS courses (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT    NOT NULL UNIQUE,
    name        TEXT    NOT NULL,
    credit      INTEGER NOT NULL DEFAULT 3 CHECK (credit BETWEEN 1 AND 10),
    instructor  TEXT    NOT NULL DEFAULT '',
    semester    TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS grades (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    course_id   INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    exam_type   TEXT    NOT NULL,
    score       REAL    NOT NULL CHECK (score BETWEEN 0 AND 100),
    weight      REAL    NOT NULL DEFAULT 1 CHECK (weight > 0),
    exam_date   TEXT    NOT NULL DEFAULT (date('now')),
    UNIQUE (student_id, course_id, exam_type)
);

CREATE INDEX IF NOT EXISTS idx_grades_student ON grades(student_id);
CREATE INDEX IF NOT EXISTS idx_grades_course ON grades(course_id);
"""

# Sürüm 2: kullanıcı hesapları, ders kayıtları (enrollment) ve mesajlaşma.
# Mevcut tablolara yalnızca NULL olabilen sütunlar eklenir; hiçbir satır silinmez.
MIGRATION_V2 = (
    "ALTER TABLE students ADD COLUMN class_year INTEGER",
    """CREATE TABLE users (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        username      TEXT    NOT NULL UNIQUE COLLATE NOCASE,
        password_hash TEXT    NOT NULL,
        role          TEXT    NOT NULL CHECK (role IN ('teacher', 'student')),
        full_name     TEXT    NOT NULL,
        student_id    INTEGER UNIQUE REFERENCES students(id) ON DELETE CASCADE,
        created_at    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
        last_login    TEXT,
        CHECK ((role = 'student') = (student_id IS NOT NULL))
    )""",
    "ALTER TABLE courses ADD COLUMN teacher_id INTEGER REFERENCES users(id) ON DELETE SET NULL",
    """CREATE TABLE enrollments (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id  INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
        course_id   INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
        created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
        UNIQUE (student_id, course_id)
    )""",
    # Notu olan her öğrenci o derse kayıtlı sayılır: mevcut veriden kayıtlar üretilir.
    """INSERT OR IGNORE INTO enrollments (student_id, course_id)
       SELECT DISTINCT student_id, course_id FROM grades""",
    """CREATE TABLE messages (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        sender_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subject      TEXT    NOT NULL,
        body         TEXT    NOT NULL,
        target_type  TEXT    NOT NULL
                     CHECK (target_type IN ('teacher', 'student', 'class', 'course')),
        target_label TEXT    NOT NULL DEFAULT '',
        parent_id    INTEGER REFERENCES messages(id) ON DELETE SET NULL,
        created_at   TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
    )""",
    """CREATE TABLE message_recipients (
        message_id  INTEGER NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
        user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        read_at     TEXT,
        PRIMARY KEY (message_id, user_id)
    )""",
    """CREATE TABLE meta (
        key   TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )""",
    "CREATE INDEX idx_enrollments_course ON enrollments(course_id)",
    "CREATE INDEX idx_recipients_user ON message_recipients(user_id, read_at)",
    "CREATE INDEX idx_messages_sender ON messages(sender_id)",
)

# Sürüm 3: dönem sonu kapanışı. Kapatılan dönemin derslerine not eklenemez ve
# mevcut notlar değiştirilemez; kural hem servis katmanında hem de tetikleyicilerle
# veritabanı düzeyinde uygulanır.
_CLOSED_COURSE = (
    "SELECT 1 FROM courses c JOIN semesters s ON s.name = c.semester "
    "WHERE c.id = {ref} AND s.closed = 1"
)
MIGRATION_V3 = (
    """CREATE TABLE semesters (
        name       TEXT    PRIMARY KEY,
        closed     INTEGER NOT NULL DEFAULT 0 CHECK (closed IN (0, 1)),
        closed_at  TEXT
    )""",
    """INSERT OR IGNORE INTO semesters (name)
       SELECT DISTINCT semester FROM courses WHERE semester <> ''""",
    f"""CREATE TRIGGER trg_grades_closed_insert BEFORE INSERT ON grades
        WHEN EXISTS ({_CLOSED_COURSE.format(ref="NEW.course_id")})
        BEGIN SELECT RAISE(ABORT, 'DONEM_KAPALI'); END""",
    f"""CREATE TRIGGER trg_grades_closed_update BEFORE UPDATE ON grades
        WHEN EXISTS ({_CLOSED_COURSE.format(ref="OLD.course_id")})
          OR EXISTS ({_CLOSED_COURSE.format(ref="NEW.course_id")})
        BEGIN SELECT RAISE(ABORT, 'DONEM_KAPALI'); END""",
)

# Sürüm 4: haftalık devamsızlık kaydı (öğrenci + ders + hafta için tek satır).
MIGRATION_V4 = (
    """CREATE TABLE attendance (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id  INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
        course_id   INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
        week        INTEGER NOT NULL CHECK (week BETWEEN 1 AND 14),
        present     INTEGER NOT NULL CHECK (present IN (0, 1)),
        UNIQUE (student_id, course_id, week)
    )""",
    "CREATE INDEX idx_attendance_course ON attendance(course_id, student_id)",
    f"""CREATE TRIGGER trg_attendance_closed_insert BEFORE INSERT ON attendance
        WHEN EXISTS ({_CLOSED_COURSE.format(ref="NEW.course_id")})
        BEGIN SELECT RAISE(ABORT, 'DONEM_KAPALI'); END""",
    f"""CREATE TRIGGER trg_attendance_closed_update BEFORE UPDATE ON attendance
        WHEN EXISTS ({_CLOSED_COURSE.format(ref="OLD.course_id")})
        BEGIN SELECT RAISE(ABORT, 'DONEM_KAPALI'); END""",
)

# Sürüm 5: "Öğrenci İşleri" rolü ve tanımlı bölümler. SQLite CHECK kısıtını
# değiştiremediği için users tablosu yeniden kurulur (satırlar ve kimlikler korunur);
# bu adımda yabancı anahtar denetimi geçici olarak kapatılır (bkz. _migrate).
MIGRATION_V5 = (
    """CREATE TABLE users_v5 (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        username      TEXT    NOT NULL UNIQUE COLLATE NOCASE,
        password_hash TEXT    NOT NULL,
        role          TEXT    NOT NULL CHECK (role IN ('teacher', 'student', 'registrar')),
        full_name     TEXT    NOT NULL,
        student_id    INTEGER UNIQUE REFERENCES students(id) ON DELETE CASCADE,
        created_at    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
        last_login    TEXT,
        CHECK ((role = 'student') = (student_id IS NOT NULL))
    )""",
    """INSERT INTO users_v5 (id, username, password_hash, role, full_name, student_id,
                            created_at, last_login)
       SELECT id, username, password_hash, role, full_name, student_id, created_at,
              last_login FROM users""",
    "DROP TABLE users",
    "ALTER TABLE users_v5 RENAME TO users",
    """CREATE TABLE departments (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT    NOT NULL UNIQUE COLLATE NOCASE,
        created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
    )""",
    """INSERT OR IGNORE INTO departments (name)
       SELECT DISTINCT department FROM students WHERE department <> ''""",
)

MIGRATIONS = {2: MIGRATION_V2, 3: MIGRATION_V3, 4: MIGRATION_V4, 5: MIGRATION_V5}
SCHEMA_VERSION = max(MIGRATIONS)


class Database:
    """Tek bir SQLite dosyasını yöneten ince katman."""

    def __init__(self, path: str | Path = ":memory:"):
        self.path = str(path)
        is_file = self.path != ":memory:"
        existed = is_file and Path(self.path).is_file() and Path(self.path).stat().st_size > 0
        if is_file:
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(SCHEMA)
        self._conn.commit()
        self.backup_path: Path | None = None
        self._migrate(backup_first=existed)

    # ------------------------------------------------------------ migration
    @property
    def schema_version(self) -> int:
        return int(self._conn.execute("PRAGMA user_version").fetchone()[0])

    def _migrate(self, backup_first: bool) -> None:
        """Eksik sürüm adımlarını sırayla ve her biri tek işlem içinde uygular."""
        current = self.schema_version
        if current >= SCHEMA_VERSION:
            return
        if backup_first:
            # Var olan bir dosya güncellenmeden önce otomatik yedeği alınır.
            target = Path(self.path)
            self.backup_path = target.with_name(f"{target.stem}.v{current or 1}-yedek.db")
            if not self.backup_path.exists():
                backup = sqlite3.connect(str(self.backup_path))
                with backup:
                    self._conn.backup(backup)
                backup.close()
        # Tablo yeniden kurulumu (sürüm 5) için yabancı anahtar denetimi işlem
        # dışında kapatılır; her adımdan sonra bütünlük ayrıca doğrulanır.
        self._conn.execute("PRAGMA foreign_keys = OFF")
        try:
            for version in sorted(v for v in MIGRATIONS if v > current):
                try:
                    self._conn.execute("BEGIN IMMEDIATE")
                    before = self._fk_violations()
                    for statement in MIGRATIONS[version]:
                        self._conn.execute(statement)
                    # Eski dosyadaki mevcut sorunlar geçişi engellemez; yalnızca
                    # bu adımın yeni bir bozulma eklemesi engellenir.
                    if self._fk_violations() > before:
                        raise sqlite3.IntegrityError(
                            f"Sürüm {version} geçişi yabancı anahtar bütünlüğünü bozdu.")
                    self._conn.execute(f"PRAGMA user_version = {int(version)}")
                    self._conn.commit()
                except Exception:
                    self._conn.rollback()
                    raise
        finally:
            self._conn.execute("PRAGMA foreign_keys = ON")

    def _fk_violations(self) -> int:
        return len(self._conn.execute("PRAGMA foreign_key_check").fetchall())

    # ----------------------------------------------------------------- meta
    def get_meta(self, key: str, default: str | None = None) -> str | None:
        row = self.query_one("SELECT value FROM meta WHERE key = ?", (key,))
        return row["value"] if row else default

    def set_meta(self, key: str, value: str) -> None:
        self.run(
            "INSERT INTO meta (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )

    @property
    def connection(self) -> sqlite3.Connection:
        return self._conn

    @contextmanager
    def cursor(self):
        """İşlemi (transaction) yöneten imleç bağlamı."""
        cur = self._conn.cursor()
        try:
            yield cur
            self._conn.commit()
        except Exception:
            self._conn.rollback()
            raise
        finally:
            cur.close()

    def execute(self, sql: str, params: tuple = ()) -> int:
        """INSERT çalıştırır, yeni kaydın id değerini döndürür."""
        with self.cursor() as cur:
            cur.execute(sql, params)
            return int(cur.lastrowid or 0)

    def run(self, sql: str, params: tuple = ()) -> int:
        """UPDATE/DELETE çalıştırır, etkilenen satır sayısını döndürür."""
        with self.cursor() as cur:
            cur.execute(sql, params)
            return cur.rowcount

    def query(self, sql: str, params: tuple = ()) -> list[dict]:
        with self.cursor() as cur:
            cur.execute(sql, params)
            return [dict(row) for row in cur.fetchall()]

    def query_one(self, sql: str, params: tuple = ()) -> dict | None:
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "Database":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
