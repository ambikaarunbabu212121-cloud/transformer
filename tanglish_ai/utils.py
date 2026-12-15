import hashlib
import hmac
import json
import re
import secrets
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "voice_agent.db"
ALLOWED_EXTENSIONS = {".mp3", ".wav", ".m4a", ".mp4", ".ogg", ".flac"}

def _connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_storage():
    with _connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL COLLATE NOCASE,
            salt TEXT NOT NULL, password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS vocabulary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL, term TEXT NOT NULL,
            spelling TEXT NOT NULL, note TEXT DEFAULT '',
            UNIQUE(user_id, term),
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL, filename TEXT NOT NULL,
            transcript TEXT DEFAULT '', tanglish TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            report_id TEXT DEFAULT '', language TEXT DEFAULT '',
            duration REAL DEFAULT 0, segments_json TEXT DEFAULT '[]',
            engine TEXT DEFAULT '', quality_notes TEXT DEFAULT '',
            audio_path TEXT DEFAULT '',
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        )""")
        existing = {r["name"] for r in conn.execute("PRAGMA table_info(history)")}
        migrations = {
            "report_id": "TEXT DEFAULT ''", "language": "TEXT DEFAULT ''",
            "language_confidence": "REAL", "duration": "REAL DEFAULT 0", "segments_json": "TEXT DEFAULT '[]'",
            "engine": "TEXT DEFAULT ''", "quality_notes": "TEXT DEFAULT ''",
            "audio_path": "TEXT DEFAULT ''"
        }
        for name, definition in migrations.items():
            if name not in existing:
                conn.execute(f"ALTER TABLE history ADD COLUMN {name} {definition}")

def _password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 310000).hex()

def register_user(username, password):
    username = (username or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", username):
        return False, "Use 3–32 characters: letters, numbers, dot, underscore or hyphen."
    if len(password or "") < 10:
        return False, "Use a password with at least 10 characters."
    salt = secrets.token_hex(16)
    try:
        with _connect() as conn:
            conn.execute("INSERT INTO users(username,salt,password_hash,created_at) VALUES(?,?,?,?)",
                         (username, salt, _password_hash(password, salt), datetime.now().isoformat(timespec="seconds")))
        user_folder(username)
        return True, "Account created successfully."
    except sqlite3.IntegrityError:
        return False, "That username is already taken."

def authenticate_user(username, password):
    with _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE username=?", ((username or "").strip(),)).fetchone()
    if not row or not hmac.compare_digest(_password_hash(password or "", row["salt"]), row["password_hash"]):
        return None
    return {"id": row["id"], "username": row["username"]}

def logout_user():
    try:
        import streamlit as st
        for key in list(st.session_state.keys()):
            del st.session_state[key]
    except Exception:
        pass

def _user_key(username):
    return hashlib.sha256(username.lower().encode()).hexdigest()[:24]

def user_folder(username):
    folder = DATA_DIR / "users" / _user_key(username)
    for child in ("audio", "reports", "vectorstores"):
        (folder / child).mkdir(parents=True, exist_ok=True)
    return folder

def save_upload(username, filename, content):
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValueError("Supported formats: MP3, WAV, M4A, MP4, OGG and FLAC.")
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", Path(filename).name)[:120]
    target = user_folder(username) / "audio" / f"{datetime.now():%Y%m%d_%H%M%S_%f}_{safe}"
    target.write_bytes(content)
    return target

def _user_id(username):
    with _connect() as conn:
        row = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
    if not row:
        raise ValueError("Account not found. Please sign in again.")
    return row["id"]

def save_history(username, filename, transcript, tanglish="", metadata=None):
    metadata = metadata or {}
    uid = _user_id(username)
    report_id = metadata.get("report_id") or f"VTT-{datetime.now():%Y%m%d%H%M%S}-{secrets.token_hex(3).upper()}"
    with _connect() as conn:
        cur = conn.execute("""INSERT INTO history
            (user_id,filename,transcript,tanglish,created_at,report_id,language,language_confidence,duration,segments_json,engine,quality_notes,audio_path)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (uid, filename, transcript, tanglish, datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
             report_id, metadata.get("language",""), metadata.get("language_confidence"),
             float(metadata.get("duration",0) or 0),
             json.dumps(metadata.get("segments",[]), ensure_ascii=False),
             metadata.get("engine",""), metadata.get("quality_notes",""), metadata.get("audio_path","")))
        return cur.lastrowid

def get_history(username):
    uid = _user_id(username)
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM history WHERE user_id=? ORDER BY id DESC", (uid,)).fetchall()
    return [dict(r) for r in rows]

def search_history(username, query):
    uid = _user_id(username)
    pattern = f"%{query}%"
    with _connect() as conn:
        rows = conn.execute("""SELECT * FROM history WHERE user_id=? AND
            (filename LIKE ? OR transcript LIKE ? OR tanglish LIKE ? OR language LIKE ?)
            ORDER BY id DESC""", (uid, pattern, pattern, pattern, pattern)).fetchall()
    return [dict(r) for r in rows]

def get_history_item(username, item_id):
    uid = _user_id(username)
    with _connect() as conn:
        row = conn.execute("SELECT * FROM history WHERE user_id=? AND id=?", (uid, item_id)).fetchone()
    return dict(row) if row else None

def delete_history_item(username, item_id):
    uid = _user_id(username)
    with _connect() as conn:
        row = conn.execute("SELECT audio_path, filename FROM history WHERE user_id=? AND id=?", (uid, item_id)).fetchone()
        if not row:
            return False
        conn.execute("DELETE FROM history WHERE user_id=? AND id=?", (uid, item_id))
    path = Path(row["audio_path"]) if row["audio_path"] else None
    if path and path.exists():
        try: path.unlink()
        except OSError: pass
    report_dir = user_folder(username) / "reports"
    report_prefix = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(row["filename"]).stem)
    for report_file in report_dir.glob(report_prefix + "_transcript.*"):
        try: report_file.unlink()
        except OSError: pass
    return True

def add_vocabulary(username, term, spelling, note=""):
    uid = _user_id(username)
    with _connect() as conn:
        conn.execute("""INSERT INTO vocabulary(user_id,term,spelling,note) VALUES(?,?,?,?)
            ON CONFLICT(user_id,term) DO UPDATE SET spelling=excluded.spelling,note=excluded.note""",
            (uid, term, spelling, note))

def get_vocabulary(username):
    uid = _user_id(username)
    with _connect() as conn:
        rows = conn.execute("SELECT term,spelling,note FROM vocabulary WHERE user_id=? ORDER BY term", (uid,)).fetchall()
    return [dict(r) for r in rows]

def get_user_stats(username):
    uid = _user_id(username)
    with _connect() as conn:
        count = conn.execute("SELECT COUNT(*) FROM history WHERE user_id=?", (uid,)).fetchone()[0]
        vocab = conn.execute("SELECT COUNT(*) FROM vocabulary WHERE user_id=?", (uid,)).fetchone()[0]
    audio_dir = user_folder(username) / "audio"
    return {"transcriptions": count, "vocabulary": vocab,
            "audio": sum(1 for p in audio_dir.iterdir() if p.is_file())}
