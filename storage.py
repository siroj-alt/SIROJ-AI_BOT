"""Suhbat tarixi va bot sozlamalarini SQLite bazada saqlash."""
import json
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path


# O'zbekiston butun yil davomida UTC+05:00 da (yozgi vaqtga o'tmaydi).
UZ_TIMEZONE = timezone(timedelta(hours=5))


def uzbekistan_day_start(timestamp: float) -> float:
    """Berilgan vaqtdagi Toshkent sanasining 00:00 chegarasi (Unix timestamp)."""
    local = datetime.fromtimestamp(timestamp, UZ_TIMEZONE)
    return local.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()


def shorten(value: str, length: int) -> str:
    return value if len(value) <= length else value[:length - 1] + "…"


class Store:
    def __init__(self, db_path: str):
        path = Path(db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path = str(path)
        with self._db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
            db.execute("""
                CREATE TABLE IF NOT EXISTS dialogs (
                    connection_id TEXT NOT NULL, chat_id INTEGER NOT NULL,
                    history_json TEXT NOT NULL, updated_at REAL NOT NULL,
                    PRIMARY KEY (connection_id, chat_id)
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS takeover (
                    connection_id TEXT NOT NULL, chat_id INTEGER NOT NULL,
                    until_ts REAL NOT NULL,
                    PRIMARY KEY (connection_id, chat_id)
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS reply_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    connection_id TEXT NOT NULL, chat_id INTEGER NOT NULL, ts REAL NOT NULL
                )
            """)
            db.execute("CREATE INDEX IF NOT EXISTS reply_events_ts ON reply_events(ts)")
            db.execute("""
                CREATE TABLE IF NOT EXISTS owner_status (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    text TEXT NOT NULL,
                    expires_at REAL NOT NULL,
                    version INTEGER NOT NULL
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS status_announcements (
                    connection_id TEXT NOT NULL, chat_id INTEGER NOT NULL,
                    version INTEGER NOT NULL, updated_at REAL NOT NULL,
                    PRIMARY KEY (connection_id, chat_id)
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS contacts (
                    chat_id INTEGER PRIMARY KEY, name TEXT NOT NULL DEFAULT '',
                    username TEXT NOT NULL DEFAULT '', grp TEXT NOT NULL DEFAULT '',
                    blocked INTEGER NOT NULL DEFAULT 0,
                    first_seen REAL NOT NULL, last_seen REAL NOT NULL,
                    msg_count INTEGER NOT NULL DEFAULT 0
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS inbox_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL,
                    chat_id INTEGER NOT NULL, name TEXT NOT NULL DEFAULT '',
                    snippet TEXT NOT NULL DEFAULT '',
                    urgent TEXT NOT NULL DEFAULT '', lead TEXT NOT NULL DEFAULT ''
                )
            """)
            db.execute("CREATE INDEX IF NOT EXISTS inbox_log_ts ON inbox_log(ts)")
            db.execute(
                "INSERT OR IGNORE INTO settings(key, value) VALUES('enabled','true')"
            )
            db.execute("DELETE FROM dialogs WHERE updated_at < ?", (time.time() - 7 * 86400,))

    def _db(self):
        conn = sqlite3.connect(self.db_path, timeout=10)
        return conn

    def is_enabled(self) -> bool:
        with self._db() as db:
            row = db.execute("SELECT value FROM settings WHERE key='enabled'").fetchone()
            return row is not None and row[0] == "true"

    def set_enabled(self, value: bool) -> None:
        with self._db() as db:
            db.execute(
                "INSERT INTO settings(key,value) VALUES('enabled',?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                ("true" if value else "false",)
            )

    def change_notices_enabled(self) -> bool:
        """O'zgarish bildirishnomalari sukut bo'yicha o'chiq (opt-in)."""
        with self._db() as db:
            row = db.execute(
                "SELECT value FROM settings WHERE key='change_notices_enabled'"
            ).fetchone()
            return bool(row and row[0] == "true")

    def set_change_notices_enabled(self, value: bool) -> None:
        with self._db() as db:
            db.execute(
                "INSERT INTO settings(key, value) VALUES('change_notices_enabled', ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                ("true" if value else "false",)
            )

    def set_owner_status(self, text: str, seconds: int) -> None:
        """Egasining qo'lda belgilagan vaqtinchalik statusi; DB diskda saqlanadi."""
        if not 5 * 60 <= seconds <= 24 * 3600:
            raise ValueError("Status 5 daqiqadan 24 soatgacha bo'lishi kerak")
        if not text.strip() or len(text) > 160:
            raise ValueError("Status uzunligi noto'g'ri")
        with self._db() as db:
            db.execute(
                "INSERT INTO owner_status(id,text,expires_at,version) VALUES(1,?,?,1) "
                "ON CONFLICT(id) DO UPDATE SET text=excluded.text, "
                "expires_at=excluded.expires_at,version=owner_status.version+1",
                (text.strip(), time.time() + seconds),
            )

    def get_owner_status(self) -> tuple[int, str, float] | None:
        """(versiya, matn, tugash vaqti) yoki muddati tugagan bo'lsa None."""
        with self._db() as db:
            row = db.execute("SELECT version,text,expires_at FROM owner_status WHERE id=1").fetchone()
        if not row or row[2] <= time.time() or not row[1]:
            return None
        return (int(row[0]), str(row[1]), float(row[2]))

    def clear_owner_status(self) -> None:
        with self._db() as db:
            db.execute("UPDATE owner_status SET text='',expires_at=0,version=version+1 WHERE id=1")

    def status_announced(self, connection_id: str, chat_id: int, version: int) -> bool:
        with self._db() as db:
            row = db.execute(
                "SELECT version FROM status_announcements WHERE connection_id=? AND chat_id=?",
                (connection_id, chat_id),
            ).fetchone()
            return bool(row and row[0] == version)

    def mark_status_announced(self, connection_id: str, chat_id: int, version: int) -> None:
        with self._db() as db:
            db.execute(
                "INSERT INTO status_announcements(connection_id,chat_id,version,updated_at) "
                "VALUES(?,?,?,?) ON CONFLICT(connection_id,chat_id) DO UPDATE SET "
                "version=excluded.version,updated_at=excluded.updated_at",
                (connection_id, chat_id, version, time.time()),
            )

    def get_history(self, connection_id: str, chat_id: int) -> list[dict]:
        with self._db() as db:
            row = db.execute(
                "SELECT history_json,updated_at FROM dialogs WHERE connection_id=? AND chat_id=?",
                (connection_id, chat_id)
            ).fetchone()
        if not row or time.time() - row[1] > 7 * 86400:
            return []
        return json.loads(row[0])

    def save_exchange(self, connection_id: str, chat_id: int,
                      user_text: str, answer: str) -> None:
        history = self.get_history(connection_id, chat_id)
        history += [
            {"role": "user", "content": user_text},
            {"role": "assistant", "content": answer},
        ]
        history = history[-12:]  # Faqat so'nggi 6 juft xabar
        with self._db() as db:
            db.execute(
                "INSERT INTO dialogs(connection_id,chat_id,history_json,updated_at)"
                " VALUES(?,?,?,?) ON CONFLICT(connection_id,chat_id)"
                " DO UPDATE SET history_json=excluded.history_json,updated_at=excluded.updated_at",
                (connection_id, chat_id, json.dumps(history, ensure_ascii=False), time.time())
            )

    def clear_chat(self, chat_id: int) -> None:
        with self._db() as db:
            db.execute("DELETE FROM dialogs WHERE chat_id=?", (chat_id,))
            db.execute("DELETE FROM status_announcements WHERE chat_id=?", (chat_id,))

    def clear_all_history(self) -> int:
        """Barcha AI chat xotirasi; Telegram xabarlari va bot sozlamalari qoladi."""
        with self._db() as db:
            result = db.execute("DELETE FROM dialogs")
            db.execute("DELETE FROM status_announcements")
            return result.rowcount

    def set_takeover(self, connection_id: str, chat_id: int, seconds: int) -> None:
        with self._db() as db:
            db.execute(
                "INSERT INTO takeover(connection_id,chat_id,until_ts) VALUES(?,?,?) "
                "ON CONFLICT(connection_id,chat_id) DO UPDATE SET until_ts=excluded.until_ts",
                (connection_id, chat_id, time.time() + seconds)
            )

    def resume_takeovers(self, chat_id: int | None = None) -> int:
        """Owner istagiga ko'ra bir chat yoki barcha chatlarda tanaffusni bekor qilish."""
        with self._db() as db:
            if chat_id is None:
                result = db.execute("DELETE FROM takeover")
            else:
                result = db.execute("DELETE FROM takeover WHERE chat_id=?", (chat_id,))
            return result.rowcount

    def in_takeover(self, connection_id: str, chat_id: int) -> bool:
        with self._db() as db:
            row = db.execute(
                "SELECT until_ts FROM takeover WHERE connection_id=? AND chat_id=?",
                (connection_id, chat_id)
            ).fetchone()
            return bool(row and row[0] > time.time())

    def today_count(self) -> int:
        since = uzbekistan_day_start(time.time())
        with self._db() as db:
            return db.execute("SELECT COUNT(*) FROM reply_events WHERE ts>=?", (since,)).fetchone()[0]

    def reserve_reply(self, connection_id: str, chat_id: int,
                      per_chat_hour: int, daily: int) -> bool:
        now = time.time()
        with self._db() as db:
            # Kechagi so'rovlar bugungi limitga ta'sir qilmasligi kerak.
            # Diagnostika uchun so'rovlar tarixini 7 kun saqlaymiz.
            db.execute("DELETE FROM reply_events WHERE ts < ?", (now - 7 * 86400,))
            db.execute("DELETE FROM dialogs WHERE updated_at < ?", (now - 7 * 86400,))
            db.execute("DELETE FROM takeover WHERE until_ts < ?", (now,))
            db.execute("DELETE FROM status_announcements WHERE updated_at < ?", (now - 7 * 86400,))
            daily_count = db.execute(
                "SELECT COUNT(*) FROM reply_events WHERE ts>=?", (uzbekistan_day_start(now),)
            ).fetchone()[0]
            if daily_count >= daily:
                return False
            per_chat_count = db.execute(
                "SELECT COUNT(*) FROM reply_events WHERE connection_id=? AND chat_id=? AND ts>=?",
                (connection_id, chat_id, now - 3600)
            ).fetchone()[0]
            if per_chat_count >= per_chat_hour:
                return False
            db.execute(
                "INSERT INTO reply_events(connection_id,chat_id,ts) VALUES(?,?,?)",
                (connection_id, chat_id, now)
            )
            return True

    # ----- umumiy sozlamalar (kalit-qiymat) -----
    def get_setting(self, key: str, default: str = "") -> str:
        with self._db() as db:
            row = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row[0] if row and row[0] is not None else default

    def set_setting(self, key: str, value: str) -> None:
        with self._db() as db:
            db.execute(
                "INSERT INTO settings(key,value) VALUES(?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, value),
            )

    def append_note(self, key: str, line: str, max_chars: int = 4000) -> bool:
        """Matnli ro'yxatga yangi qator qo'shadi; sig'masa False."""
        line = " ".join(line.split())
        if not line:
            return False
        current = self.get_setting(key)
        new = (current + "\n" if current else "") + line
        if len(new) > max_chars:
            return False
        self.set_setting(key, new)
        return True

    # ----- kontaktlar -----
    def upsert_contact(self, chat_id: int, name: str, username: str) -> dict:
        now = time.time()
        with self._db() as db:
            db.execute(
                "INSERT INTO contacts(chat_id,name,username,first_seen,last_seen,msg_count) "
                "VALUES(?,?,?,?,?,1) ON CONFLICT(chat_id) DO UPDATE SET "
                "name=excluded.name, username=excluded.username, "
                "last_seen=excluded.last_seen, msg_count=contacts.msg_count+1",
                (chat_id, shorten(name or "", 60), shorten(username or "", 40), now, now),
            )
            db.execute("DELETE FROM contacts WHERE last_seen < ? AND blocked=0 AND grp=''",
                       (now - 90 * 86400,))
        return self.get_contact(chat_id)

    def get_contact(self, chat_id: int) -> dict | None:
        with self._db() as db:
            row = db.execute(
                "SELECT chat_id,name,username,grp,blocked,msg_count FROM contacts WHERE chat_id=?",
                (chat_id,),
            ).fetchone()
        if not row:
            return None
        return {"chat_id": row[0], "name": row[1], "username": row[2],
                "grp": row[3], "blocked": bool(row[4]), "msg_count": row[5]}

    def list_contacts(self, limit: int = 15) -> list[dict]:
        with self._db() as db:
            rows = db.execute(
                "SELECT chat_id,name,username,grp,blocked,msg_count FROM contacts "
                "ORDER BY last_seen DESC LIMIT ?", (limit,),
            ).fetchall()
        return [{"chat_id": r[0], "name": r[1], "username": r[2], "grp": r[3],
                 "blocked": bool(r[4]), "msg_count": r[5]} for r in rows]

    def set_contact_group(self, chat_id: int, grp: str) -> bool:
        with self._db() as db:
            return db.execute("UPDATE contacts SET grp=? WHERE chat_id=?", (grp, chat_id)).rowcount > 0

    def set_contact_blocked(self, chat_id: int, blocked: bool) -> bool:
        with self._db() as db:
            return db.execute("UPDATE contacts SET blocked=? WHERE chat_id=?",
                              (1 if blocked else 0, chat_id)).rowcount > 0

    # ----- kiruvchi xabarlar jurnali (kunlik xulosa uchun, 3 kun) -----
    def log_inbox(self, chat_id: int, name: str, snippet: str) -> int:
        now = time.time()
        with self._db() as db:
            db.execute("DELETE FROM inbox_log WHERE ts < ?", (now - 3 * 86400,))
            cur = db.execute(
                "INSERT INTO inbox_log(ts,chat_id,name,snippet) VALUES(?,?,?,?)",
                (now, chat_id, shorten(name or "", 60), shorten(" ".join((snippet or "").split()), 100)),
            )
            return int(cur.lastrowid)

    def mark_inbox(self, log_id: int, urgent: str = "", lead: str = "") -> None:
        with self._db() as db:
            db.execute("UPDATE inbox_log SET urgent=?, lead=? WHERE id=?",
                       (shorten(urgent, 120), shorten(lead, 200), log_id))

    def inbox_since(self, since_ts: float) -> list[dict]:
        with self._db() as db:
            rows = db.execute(
                "SELECT ts,chat_id,name,snippet,urgent,lead FROM inbox_log WHERE ts>=? ORDER BY ts",
                (since_ts,),
            ).fetchall()
        return [{"ts": r[0], "chat_id": r[1], "name": r[2], "snippet": r[3],
                 "urgent": r[4], "lead": r[5]} for r in rows]

    def daily_reply_counts(self, days: int = 7) -> list[tuple[str, int]]:
        """So'nggi kunlar bo'yicha AI so'rovlari soni (eng yangisi oxirida)."""
        today = uzbekistan_day_start(time.time())
        result = []
        with self._db() as db:
            for i in range(days - 1, -1, -1):
                start = today - i * 86400
                n = db.execute("SELECT COUNT(*) FROM reply_events WHERE ts>=? AND ts<?",
                               (start, start + 86400)).fetchone()[0]
                result.append((datetime.fromtimestamp(start, UZ_TIMEZONE).strftime("%d.%m"), n))
        return result
