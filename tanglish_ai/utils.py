
import os

FFMPEG_BIN = (
    r"C:\Users\HP\AppData\Local\Microsoft\WinGet\Packages"
    r"\Gyan.FFmpeg.Shared_Microsoft.Winget.Source_8wekyb3d8bbwe"
    r"\ffmpeg-9.1-full_build-shared\bin"
)

# Make FFmpeg and FFprobe visible to Python
os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ.get("PATH", "")

from pydub import AudioSegment

AudioSegment.converter = os.path.join(FFMPEG_BIN, "ffmpeg.exe")
AudioSegment.ffmpeg = AudioSegment.converter
AudioSegment.ffprobe = os.path.join(FFMPEG_BIN, "ffprobe.exe")
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
from pathlib import Path
from datetime import datetime



BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "tanglish_ai.db"

def init_storage():
    DATA_DIR.mkdir(exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL COLLATE NOCASE,
            salt TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS vocabulary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            term TEXT NOT NULL,
            spelling TEXT NOT NULL,
            note TEXT DEFAULT '',
            UNIQUE(user_id, term),
            FOREIGN KEY(user_id) REFERENCES users(id)
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            transcript TEXT DEFAULT '',
            tanglish TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )""")
        conn.commit()

def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def _password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 310000).hex()

def _username_ok(username):
    return bool(re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", username or ""))

def register_user(username, password):
    username = (username or "").strip()
    if not _username_ok(username):
        return False, "Use 3–32 characters: letters, numbers, dot, underscore or hyphen."
    salt = secrets.token_hex(16)
    digest = _password_hash(password, salt)
    try:
        with _connect() as conn:
            conn.execute(
                "INSERT INTO users(username,salt,password_hash,created_at) VALUES(?,?,?,?)",
                (username, salt, digest, datetime.now().isoformat(timespec="seconds"))
            )
        user_folder(username)
        return True, "Account created successfully."
    except sqlite3.IntegrityError:
        return False, "That username is already taken."

def authenticate_user(username, password):
    with _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ?", ((username or "").strip(),)).fetchone()
    if not row:
        return None
    candidate = _password_hash(password, row["salt"])
    if not hmac.compare_digest(candidate, row["password_hash"]):
        return None
    return {"id": row["id"], "username": row["username"]}

def logout_user():
    for key in ("user", "current_transcript", "current_tanglish", "current_filename", "current_history_id", "audio_path"):
        st_value = key
        # Streamlit session state is cleared by the caller.
        try:
            import streamlit as st
            if st_value in st.session_state:
                del st.session_state[st_value]
        except Exception:
            pass

def _safe_user_key(username):
    return hashlib.sha256(username.lower().encode("utf-8")).hexdigest()[:20]

def user_folder(username):
    folder = DATA_DIR / "users" / _safe_user_key(username)
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("audio", "exports", "vectorstores"):
        (folder / name).mkdir(exist_ok=True)
    return folder

def save_upload(username, filename, content):
    suffix = Path(filename).suffix.lower()
    if suffix not in {".mp3", ".wav", ".m4a"}:
        raise ValueError("Unsupported audio format. Upload MP3, WAV or M4A.")
    safe_name = re.sub(r"[^A-Za-z0-9_.-]", "_", Path(filename).name)[:120]
    target = user_folder(username) / "audio" / f"{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_{safe_name}"
    target.write_bytes(content)
    return target

def _user_id(username):
    with _connect() as conn:
        row = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
    if not row:
        raise ValueError("Account not found. Please sign in again.")
    return row["id"]

def save_history(username, filename, transcript, tanglish):
    uid = _user_id(username)
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO history(user_id,filename,transcript,tanglish,created_at) VALUES(?,?,?,?,?)",
            (uid, filename, transcript, tanglish, datetime.now().strftime("%Y-%m-%d %H:%M"))
        )
        return cur.lastrowid

def get_history(username):
    uid = _user_id(username)
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM history WHERE user_id=? ORDER BY id DESC", (uid,)).fetchall()
    return [dict(x) for x in rows]

def search_history(username, query):
    uid = _user_id(username)
    pattern = f"%{query}%"
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM history WHERE user_id=? AND (filename LIKE ? OR transcript LIKE ? OR tanglish LIKE ?) ORDER BY id DESC",
            (uid, pattern, pattern, pattern)
        ).fetchall()
    return [dict(x) for x in rows]

def add_vocabulary(username, term, spelling, note=""):
    uid = _user_id(username)
    with _connect() as conn:
        conn.execute(
            """INSERT INTO vocabulary(user_id,term,spelling,note) VALUES(?,?,?,?)
               ON CONFLICT(user_id,term) DO UPDATE SET spelling=excluded.spelling,note=excluded.note""",
            (uid, term, spelling, note)
        )

def get_vocabulary(username):
    uid = _user_id(username)
    with _connect() as conn:
        rows = conn.execute("SELECT term,spelling,note FROM vocabulary WHERE user_id=? ORDER BY term", (uid,)).fetchall()
    return [dict(x) for x in rows]

def get_user_stats(username):
    uid = _user_id(username)
    with _connect() as conn:
        transcriptions = conn.execute("SELECT COUNT(*) FROM history WHERE user_id=?", (uid,)).fetchone()[0]
        vocabulary = conn.execute("SELECT COUNT(*) FROM vocabulary WHERE user_id=?", (uid,)).fetchone()[0]
    audio_dir = user_folder(username) / "audio"
    audio_count = sum(1 for p in audio_dir.iterdir() if p.is_file())
    return {"transcriptions": transcriptions, "vocabulary": vocabulary, "audio": audio_count}
