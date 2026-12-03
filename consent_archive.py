"""Short-lived, explicit opt-in message snapshots for Telegram Business chats.

Privacy model: do NOT cache any third-party message unless its sender has personally
opted in via the bot DM. Never archive protected or self-destructing media.
Media: file_id is stored temporarily, not the raw file bytes.
"""
import sqlite3
import time
from dataclasses import dataclass

ARCHIVE_TTL_SECONDS = 3600
MAX_MESSAGES_PER_USER = 100
MAX_TEXT_LENGTH = 2400


@dataclass(frozen=True)
class Snapshot:
    connection_id: str
    chat_id: int
    message_id: int
    sender_id: int
    sender_name: str
    username: str | None
    text: str
    media_kind: str | None
    media_file_id: str | None


def extract_message(msg) -> tuple[str, str | None, str | None]:
    """Extract only plain media which Telegram normally exposes to Business bots."""
    text = (getattr(msg, 'text', None) or getattr(msg, 'caption', None) or '')[:MAX_TEXT_LENGTH]
    # Do not copy forward-protected, view-once, or other restricted content.
    if (getattr(msg, 'has_protected_content', False)
            or getattr(msg, 'self_destruct_type', None)
            or getattr(msg, 'ttl_seconds', None)):
        return '', None, None
    photo = getattr(msg, 'photo', None)
    if photo:
        return text, 'photo', photo[-1].file_id
    for attr in ('video', 'document', 'audio', 'voice', 'animation', 'video_note'):
        media = getattr(msg, attr, None)
        if media and getattr(media, 'file_id', None):
            return text, attr, media.file_id
    return text, None, None


class ConsentArchive:
    def __init__(self, path: str):
        self.path = path
        with self._db() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS archive_consent (
                sender_id INTEGER PRIMARY KEY, granted_at REAL NOT NULL
            )''')
            db.execute('''CREATE TABLE IF NOT EXISTS archive_messages (
                connection_id TEXT NOT NULL, chat_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL, sender_id INTEGER NOT NULL,
                sender_name TEXT NOT NULL, username TEXT,
                text TEXT NOT NULL, media_kind TEXT, media_file_id TEXT,
                expires_at REAL NOT NULL,
                PRIMARY KEY (connection_id, chat_id, message_id)
            )''')
            db.execute('CREATE INDEX IF NOT EXISTS archive_expires ON archive_messages(expires_at)')
            db.execute('CREATE INDEX IF NOT EXISTS archive_user ON archive_messages(sender_id)')

    def _db(self):
        return sqlite3.connect(self.path, timeout=10)

    def purge_expired(self) -> int:
        with self._db() as db:
            cur = db.execute('DELETE FROM archive_messages WHERE expires_at <= ?', (time.time(),))
            return cur.rowcount

    def grant(self, sender_id: int):
        with self._db() as db:
            db.execute('INSERT INTO archive_consent(sender_id,granted_at) VALUES(?,?) '
                       'ON CONFLICT(sender_id) DO UPDATE SET granted_at=excluded.granted_at',
                       (sender_id, time.time()))

    def revoke(self, sender_id: int):
        with self._db() as db:
            db.execute('DELETE FROM archive_consent WHERE sender_id=?', (sender_id,))
            db.execute('DELETE FROM archive_messages WHERE sender_id=?', (sender_id,))

    def is_consented(self, sender_id: int) -> bool:
        with self._db() as db:
            row = db.execute('SELECT 1 FROM archive_consent WHERE sender_id=?', (sender_id,)).fetchone()
        return bool(row)

    def clear_all(self):
        with self._db() as db:
            db.execute('DELETE FROM archive_messages')

    def capture(self, msg) -> bool:
        """Save only if the original sender actively opted in. Never handle owner texts."""
        user = getattr(msg, 'from_user', None)
        if not user or getattr(user, 'is_bot', False):
            return False
        if getattr(msg, 'sender_business_bot', None):
            return False
        text, kind, fid = extract_message(msg)
        if not text and not fid:
            return False
        now = time.time()
        self.purge_expired()
        snapshot = (
            msg.business_connection_id, msg.chat.id, msg.message_id, user.id,
            (user.full_name or '')[:120], (user.username or '')[:40] or None,
            text, kind, fid, now + ARCHIVE_TTL_SECONDS,
        )
        with self._db() as db:
            # Atomically check consent and store the snapshot. If the sender revokes
            # consent concurrently, it cannot leave an orphaned new snapshot.
            db.execute('BEGIN IMMEDIATE')
            if not db.execute('SELECT 1 FROM archive_consent WHERE sender_id=?',
                              (user.id,)).fetchone():
                return False
            db.execute('''INSERT INTO archive_messages (
                connection_id, chat_id, message_id, sender_id, sender_name, username,
                text, media_kind, media_file_id, expires_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(connection_id, chat_id, message_id) DO UPDATE SET
                sender_name=excluded.sender_name, username=excluded.username,
                text=excluded.text, media_kind=excluded.media_kind,
                media_file_id=excluded.media_file_id, expires_at=excluded.expires_at''',
                snapshot)
            # Keep at most 100 newest entries per consented sender.
            db.execute('''DELETE FROM archive_messages
                WHERE sender_id=? AND rowid NOT IN (
                    SELECT rowid FROM archive_messages WHERE sender_id=?
                    ORDER BY expires_at DESC LIMIT ?
                )''', (user.id, user.id, MAX_MESSAGES_PER_USER))
        return True

    @staticmethod
    def _row(row):
        return Snapshot(*row)

    def get(self, connection_id: str, chat_id: int, message_id: int) -> Snapshot | None:
        self.purge_expired()
        with self._db() as db:
            row = db.execute('''SELECT m.connection_id,m.chat_id,m.message_id,m.sender_id,
                       m.sender_name,m.username,m.text,m.media_kind,m.media_file_id
                    FROM archive_messages m
                    JOIN archive_consent c ON c.sender_id=m.sender_id
                    WHERE m.connection_id=? AND m.chat_id=? AND m.message_id=?''',
                (connection_id, chat_id, message_id)).fetchone()
        return self._row(row) if row else None

    def pop_deleted(self, connection_id: str, chat_id: int, message_ids) -> list[Snapshot]:
        self.purge_expired()
        result = []
        with self._db() as db:
            for message_id in list(message_ids)[:100]:
                row = db.execute('''SELECT m.connection_id,m.chat_id,m.message_id,m.sender_id,
                         m.sender_name,m.username,m.text,m.media_kind,m.media_file_id
                      FROM archive_messages m
                      JOIN archive_consent c ON c.sender_id=m.sender_id
                      WHERE m.connection_id=? AND m.chat_id=? AND m.message_id=?''',
                      (connection_id, chat_id, message_id)).fetchone()
                if row:
                    result.append(self._row(row))
                db.execute('''DELETE FROM archive_messages
                          WHERE connection_id=? AND chat_id=? AND message_id=?''',
                           (connection_id, chat_id, message_id))
        return result