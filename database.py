import sqlite3
import json
import uuid
import os
import hashlib
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env.local"), override=False)
load_dotenv(os.path.join(BASE_DIR, ".env"), override=False)

DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE_DIR, "leaderboard.db"))


def _normalize_pg_url(url: str) -> str:
    url = url.strip().strip('"').strip("'").strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    return url


DATABASE_URL = _normalize_pg_url(os.environ.get("DATABASE_URL", ""))
DATABASE_URL_UNPOOLED = _normalize_pg_url(os.environ.get("DATABASE_URL_UNPOOLED", "")) or DATABASE_URL
USE_POSTGRES = bool(DATABASE_URL)

if USE_POSTGRES:
    import psycopg
    from psycopg.rows import dict_row
    from psycopg_pool import ConnectionPool
    INTEGRITY_ERRORS = (sqlite3.IntegrityError, psycopg.IntegrityError)
    _pg_pool: Optional[ConnectionPool] = None
else:
    INTEGRITY_ERRORS = (sqlite3.IntegrityError,)
    _pg_pool = None


def _get_pg_pool():
    global _pg_pool
    if _pg_pool is None:
        _pg_pool = ConnectionPool(
            conninfo=DATABASE_URL,
            min_size=0,
            max_size=10,
            max_idle=60,
            check=ConnectionPool.check_connection,
            kwargs={"row_factory": dict_row},
        )
    return _pg_pool


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(tzinfo=None).isoformat()


class _CompatCursor:
    def __init__(self, cursor, is_postgres: bool):
        self._cursor = cursor
        self._is_postgres = is_postgres

    def execute(self, query: str, params=None):
        if self._is_postgres:
            query = query.replace("?", "%s")
        if params is None:
            self._cursor.execute(query)
        else:
            self._cursor.execute(query, params)
        return self

    def executemany(self, query: str, params_seq):
        if self._is_postgres:
            query = query.replace("?", "%s")
        self._cursor.executemany(query, params_seq)
        return self

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    @property
    def rowcount(self):
        return self._cursor.rowcount


class _CompatConnection:
    def __init__(self, conn, is_postgres: bool, pool=None):
        self._conn = conn
        self._is_postgres = is_postgres
        self._pool = pool

    def cursor(self):
        return _CompatCursor(self._conn.cursor(), self._is_postgres)

    def execute(self, query: str, params=None):
        cur = self.cursor()
        cur.execute(query, params)
        return cur

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        if self._pool is not None:
            try:
                if self._conn.info.transaction_status != 0:
                    self._conn.rollback()
            except Exception:
                pass
            self._pool.putconn(self._conn)
        else:
            self._conn.close()


def hash_password(password: str) -> str:
    # SHA-256 with configurable application salt
    salt = os.environ.get("SECRET_SALT", "score_leader_secure_salt_2026")
    return hashlib.sha256((salt + password).encode('utf-8')).hexdigest()

def verify_password(password: str, hashed: str) -> bool:
    return hash_password(password) == hashed

def get_connection(direct: bool = False):
    if USE_POSTGRES:
        if direct:
            conn = psycopg.connect(DATABASE_URL_UNPOOLED, row_factory=dict_row)
            return _CompatConnection(conn, is_postgres=True)
        pool = _get_pg_pool()
        conn = pool.getconn()
        return _CompatConnection(conn, is_postgres=True, pool=pool)
    db_dir = os.path.dirname(os.path.abspath(DB_PATH))
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return _CompatConnection(conn, is_postgres=False)

def init_db():
    # Use direct/unpooled connection for schema migrations when on Neon Postgres
    conn = get_connection(direct=True)
    cursor = conn.cursor()

    # Users Table for Teacher Authentication
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        username TEXT UNIQUE NOT NULL,
        email TEXT DEFAULT '',
        password_hash TEXT NOT NULL,
        full_name TEXT DEFAULT 'Преподаватель',
        avatar TEXT DEFAULT '👩‍🏫',
        role TEXT DEFAULT 'teacher',
        is_superuser INTEGER DEFAULT 0,
        created_at TEXT NOT NULL
    )
    """)

    for col, c_type in [("role", "TEXT DEFAULT 'teacher'"), ("is_superuser", "INTEGER DEFAULT 0")]:
        if USE_POSTGRES:
            cursor.execute(f"ALTER TABLE users ADD COLUMN IF NOT EXISTS {col} {c_type}")
        else:
            try:
                cursor.execute(f"ALTER TABLE users ADD COLUMN {col} {c_type}")
            except sqlite3.OperationalError:
                pass

    # Active Sessions Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        token TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS boards (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        board_type TEXT NOT NULL DEFAULT 'leaderboard',
        description TEXT DEFAULT '',
        category TEXT DEFAULT 'general',
        icon TEXT DEFAULT 'trophy',
        card_theme TEXT DEFAULT 'blue',
        bg_theme TEXT DEFAULT 'sky_blue',
        metric_name TEXT DEFAULT 'Звезды',
        metric_unit TEXT DEFAULT '⭐',
        sort_direction TEXT DEFAULT 'desc',
        target_goal REAL DEFAULT 0,
        theme TEXT DEFAULT 'purple',
        columns_config TEXT DEFAULT '[]',
        scorekeeper_token TEXT NOT NULL,
        admin_token TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)
    
    # Run safe column migrations for existing databases
    for col, c_type in [("category", "TEXT DEFAULT 'general'"), 
                        ("icon", "TEXT DEFAULT 'trophy'"), 
                        ("card_theme", "TEXT DEFAULT 'blue'"),
                        ("bg_theme", "TEXT DEFAULT 'sky_blue'")]:
        if USE_POSTGRES:
            cursor.execute(f"ALTER TABLE boards ADD COLUMN IF NOT EXISTS {col} {c_type}")
        else:
            try:
                cursor.execute(f"ALTER TABLE boards ADD COLUMN {col} {c_type}")
            except sqlite3.OperationalError:
                pass

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS participants (
        id TEXT PRIMARY KEY,
        board_id TEXT NOT NULL,
        name TEXT NOT NULL,
        team TEXT DEFAULT '',
        avatar TEXT DEFAULT '👤',
        score REAL DEFAULT 0,
        breakdown TEXT DEFAULT '{}',
        avatar_bg TEXT DEFAULT 'sky',
        row_bg TEXT DEFAULT 'default',
        created_at TEXT NOT NULL,
        FOREIGN KEY (board_id) REFERENCES boards(id) ON DELETE CASCADE
    )
    """)

    for col, c_type in [("avatar_bg", "TEXT DEFAULT 'sky'"), ("row_bg", "TEXT DEFAULT 'default'")]:
        if USE_POSTGRES:
            cursor.execute(f"ALTER TABLE participants ADD COLUMN IF NOT EXISTS {col} {c_type}")
        else:
            try:
                cursor.execute(f"ALTER TABLE participants ADD COLUMN {col} {c_type}")
            except sqlite3.OperationalError:
                pass
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS activity_log (
        id TEXT PRIMARY KEY,
        board_id TEXT NOT NULL,
        message TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        FOREIGN KEY (board_id) REFERENCES boards(id) ON DELETE CASCADE
    )
    """)
    
    conn.commit()
    conn.close()
    
    seed_scoreleader_demo_data()

def ensure_superuser() -> None:
    """Create or sync the pre-configured superuser on startup (no shell required on Render)."""
    su_username = os.environ.get("SUPERUSER_USERNAME", "admin").strip().lower() or "admin"
    su_password = os.environ.get("SUPERUSER_PASSWORD", "admin12345")
    su_email = os.environ.get("SUPERUSER_EMAIL", "admin@scoreleader.school").strip()
    su_name = os.environ.get("SUPERUSER_NAME", "Super Admin").strip() or "Super Admin"
    su_avatar = os.environ.get("SUPERUSER_AVATAR", "🛡️").strip() or "🛡️"

    conn = get_connection()
    cursor = conn.cursor()
    pw_hash = hash_password(su_password)
    now = _utc_now_iso()

    cursor.execute("SELECT id FROM users WHERE username = ?", (su_username,))
    existing = cursor.fetchone()
    if not existing:
        cursor.execute("""
        INSERT INTO users (id, username, email, password_hash, full_name, avatar, role, is_superuser, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (f"su-{su_username}", su_username, su_email, pw_hash, su_name, su_avatar, "superuser", 1, now))
    else:
        cursor.execute("""
        UPDATE users
        SET password_hash = ?, email = ?, full_name = ?, avatar = ?, role = 'superuser', is_superuser = 1
        WHERE username = ?
        """, (pw_hash, su_email, su_name, su_avatar, su_username))

    conn.commit()
    conn.close()


def seed_scoreleader_demo_data():
    ensure_superuser()

    conn = get_connection()
    cursor = conn.cursor()

    # Seed User Umidjon / teacher67
    pw_hash_umid = hash_password("teacher67")
    now = _utc_now_iso()
    cursor.execute("SELECT id FROM users WHERE username = 'umidjon'")
    if not cursor.fetchone():
        cursor.execute("""
        INSERT INTO users (id, username, email, password_hash, full_name, avatar, role, is_superuser, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, ("umidjon-1", "umidjon", "umidjon@scoreleader.school", pw_hash_umid, "Umidjon", "👨‍🏫", "superuser", 1, now))
    else:
        cursor.execute("UPDATE users SET password_hash = ?, full_name = 'Umidjon', role = 'superuser', is_superuser = 1 WHERE username = 'umidjon'", (pw_hash_umid,))

    # Seed Default Teacher Account (teacher / 123456)
    cursor.execute("SELECT id FROM users WHERE username = 'teacher'")
    if not cursor.fetchone():
        t_id = "teacher-1"
        pw_hash = hash_password("123456")
        cursor.execute("""
        INSERT INTO users (id, username, email, password_hash, full_name, avatar, role, is_superuser, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (t_id, "teacher", "teacher@scoreleader.school", pw_hash, "Елена Сергеевна", "👩‍🏫", "teacher", 0, now))
    conn.commit()

    # If boards already exist in the database, skip demo seeding
    cursor.execute("SELECT COUNT(*) AS cnt FROM boards")
    row = cursor.fetchone()
    if row and row["cnt"] > 0:
        conn.close()
        return

    demo_groups = [
        {
            "id": "eng-a1",
            "title": "Английский A1",
            "description": "12 участников • Уровень Beginner",
            "category": "english_a1",
            "icon": "big_ben",
            "card_theme": "blue",
            "theme": "purple",
            "students": [
                ("Алиса", "👩", 125), ("Максим", "🐼", 118), ("София", "🦊", 112),
                ("Артём", "🦁", 108), ("Ева", "🐱", 104), ("Даниил", "🚀", 98),
                ("Полина", "🌸", 95), ("Кирилл", "⚡", 90), ("Анна", "🌟", 88),
                ("Михаил", "🎯", 82), ("Варвара", "🦄", 79), ("Тимофей", "🐻", 75),
            ],
        },
        {
            "id": "eng-a2",
            "title": "Английский A2",
            "description": "10 участников • Уровень Pre-Intermediate",
            "category": "english_a2",
            "icon": "bus",
            "card_theme": "pink",
            "theme": "purple",
            "students": [
                ("Виктория", "👑", 140), ("Роман", "🎩", 132), ("Дарья", "🎨", 124),
                ("Илья", "🎸", 119), ("Ксения", "🌺", 115), ("Матвей", "⚽", 110),
                ("Вероника", "🦋", 105), ("Егор", "🏄", 98), ("Алёна", "🧁", 94),
                ("Фёдор", "🎮", 89),
            ],
        },
        {
            "id": "speaking-club",
            "title": "Разговорный клуб",
            "description": "8 участников • Практика говорения",
            "category": "speaking_club",
            "icon": "headphones",
            "card_theme": "mint",
            "theme": "emerald",
            "students": [
                ("Денис", "🎧", 160), ("Марина", "🎤", 155), ("Олег", "💡", 148),
                ("Светлана", "✨", 142), ("Павел", "☕", 135), ("Наталья", "🌻", 130),
                ("Константин", "🛹", 125), ("Яна", "🌈", 120),
            ],
        },
        {
            "id": "summer-course",
            "title": "Летний курс",
            "description": "15 участников • Интенсивная программа",
            "category": "summer_course",
            "icon": "palm",
            "card_theme": "amber",
            "theme": "purple",
            "students": [
                ("Глеб", "🏝️", 175), ("Алина", "🍉", 168), ("Борис", "🕶️", 159),
                ("Диана", "🐬", 150), ("Никита", "🍦", 145),
            ],
        },
        {
            "id": "exam-prep",
            "title": "Подготовка к экзамену",
            "description": "11 участников • Cambridge & IELTS",
            "category": "exam_prep",
            "icon": "book",
            "card_theme": "purple",
            "theme": "purple",
            "students": [
                ("Владислав", "🎓", 195), ("Елизавета", "📚", 188), ("Андрей", "🏆", 180),
                ("Татьяна", "⭐", 175), ("Ярослав", "🔬", 170),
            ],
        },
    ]

    board_rows = []
    participant_rows = []
    log_rows = []
    for g in demo_groups:
        board_rows.append((
            g["id"], g["title"], "leaderboard", g["description"], g["category"],
            g["icon"], g["card_theme"], "Звезды", "⭐", "desc", 0, g["theme"],
            "[]", str(uuid.uuid4())[:12], str(uuid.uuid4())[:16], now
        ))
        for name, avatar, score in g["students"]:
            participant_rows.append((
                str(uuid.uuid4())[:8], g["id"], name, "", avatar, score, "{}", "sky", now
            ))
            log_rows.append((
                str(uuid.uuid4())[:8], g["id"], f"Добавлен ученик: {name}", now
            ))

    cursor.executemany("""
    INSERT INTO boards (id, title, board_type, description, category, icon, card_theme, metric_name, metric_unit, sort_direction, target_goal, theme, columns_config, scorekeeper_token, admin_token, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT (id) DO NOTHING
    """, board_rows)
    cursor.executemany("""
    INSERT INTO participants (id, board_id, name, team, avatar, score, breakdown, avatar_bg, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, participant_rows)
    cursor.executemany("""
    INSERT INTO activity_log (id, board_id, message, timestamp)
    VALUES (?, ?, ?, ?)
    """, log_rows)

    conn.commit()
    conn.close()

def create_user(username: str, password: str, full_name: str = "Преподаватель", avatar: str = "👩‍🏫", email: str = "", role: str = "teacher", is_superuser: bool = False) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    u_id = str(uuid.uuid4())[:10]
    pw_hash = hash_password(password)
    now = _utc_now_iso()
    su_flag = 1 if is_superuser else 0
    try:
        cursor.execute("""
        INSERT INTO users (id, username, email, password_hash, full_name, avatar, role, is_superuser, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (u_id, username.strip().lower(), email.strip(), pw_hash, full_name.strip(), avatar.strip(), role, su_flag, now))
        conn.commit()
        conn.close()
        return {
            "id": u_id,
            "username": username.strip().lower(),
            "full_name": full_name.strip(),
            "avatar": avatar.strip(),
            "role": role,
            "is_superuser": bool(su_flag)
        }
    except INTEGRITY_ERRORS:
        conn.rollback()
        conn.close()
        return None

def authenticate_user(username: str, password: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username.strip().lower(),))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    user = dict(row)
    if verify_password(password, user["password_hash"]):
        return {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "full_name": user["full_name"],
            "avatar": user["avatar"],
            "role": user.get("role") or "teacher",
            "is_superuser": bool(user.get("is_superuser"))
        }
    return None

def create_session(user_id: str) -> str:
    conn = get_connection()
    cursor = conn.cursor()
    token = uuid.uuid4().hex
    now = _utc_now_iso()
    cursor.execute("""
    INSERT INTO sessions (token, user_id, created_at)
    VALUES (?, ?, ?)
    """, (token, user_id, now))
    conn.commit()
    conn.close()
    return token

def get_user_by_session(token: str) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT u.id, u.username, u.email, u.full_name, u.avatar, u.role, u.is_superuser
    FROM users u
    JOIN sessions s ON u.id = s.user_id
    WHERE s.token = ?
    """, (token,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    user = dict(row)
    user["role"] = user.get("role") or "teacher"
    user["is_superuser"] = bool(user.get("is_superuser"))
    return user

def delete_session(token: str) -> bool:
    if not token:
        return False
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM sessions WHERE token = ?", (token,))
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return success

def create_board_with_id(board_id: str, title: str, board_type: str = 'leaderboard', description: str = '',
                         category: str = 'general', icon: str = 'trophy', card_theme: str = 'blue',
                         metric_name: str = 'Звезды', metric_unit: str = '⭐',
                         sort_direction: str = 'desc', target_goal: float = 0,
                         theme: str = 'purple', columns_config: list = None) -> Dict[str, Any]:
    conn = get_connection()
    cursor = conn.cursor()
    scorekeeper_token = str(uuid.uuid4())[:12]
    admin_token = str(uuid.uuid4())[:16]
    now = _utc_now_iso()
    cols_json = json.dumps(columns_config or [])

    cursor.execute("""
    INSERT INTO boards (id, title, board_type, description, category, icon, card_theme, metric_name, metric_unit, sort_direction, target_goal, theme, columns_config, scorekeeper_token, admin_token, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT (id) DO UPDATE SET
        title = EXCLUDED.title,
        board_type = EXCLUDED.board_type,
        description = EXCLUDED.description,
        category = EXCLUDED.category,
        icon = EXCLUDED.icon,
        card_theme = EXCLUDED.card_theme,
        metric_name = EXCLUDED.metric_name,
        metric_unit = EXCLUDED.metric_unit,
        sort_direction = EXCLUDED.sort_direction,
        target_goal = EXCLUDED.target_goal,
        theme = EXCLUDED.theme,
        columns_config = EXCLUDED.columns_config,
        scorekeeper_token = EXCLUDED.scorekeeper_token,
        admin_token = EXCLUDED.admin_token,
        created_at = EXCLUDED.created_at
    """, (board_id, title, board_type, description, category, icon, card_theme, metric_name, metric_unit, sort_direction, target_goal, theme, cols_json, scorekeeper_token, admin_token, now))
    
    conn.commit()
    conn.close()
    return get_board(board_id)

def create_board(title: str, board_type: str = 'leaderboard', description: str = '',
                 category: str = 'general', icon: str = 'trophy', card_theme: str = 'blue',
                 metric_name: str = 'Звезды', metric_unit: str = '⭐',
                 sort_direction: str = 'desc', target_goal: float = 0,
                 theme: str = 'purple', columns_config: list = None) -> Dict[str, Any]:
    board_id = str(uuid.uuid4())[:8]
    return create_board_with_id(board_id, title, board_type, description, category, icon, card_theme, metric_name, metric_unit, sort_direction, target_goal, theme, columns_config)


def find_recent_board_by_title(title: str, within_seconds: int = 15) -> Optional[Dict[str, Any]]:
    """Return an existing board with the same title created within the last N seconds to prevent accidental duplicate submits."""
    clean_title = title.strip()
    if not clean_title:
        return None
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, created_at FROM boards WHERE title = ? ORDER BY created_at DESC LIMIT 1", (clean_title,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    try:
        created_dt = datetime.fromisoformat(row["created_at"])
        now_dt = datetime.now(timezone.utc).replace(tzinfo=None)
        if (now_dt - created_dt).total_seconds() <= within_seconds:
            return get_board(row["id"])
    except Exception:
        pass
    return None

def get_board(board_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM boards WHERE id = ?", (board_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None
    
    board = dict(row)
    board["columns_config"] = json.loads(board["columns_config"]) if board.get("columns_config") else []
    
    cursor.execute("SELECT * FROM participants WHERE board_id = ?", (board_id,))
    part_rows = cursor.fetchall()
    participants = []
    for p in part_rows:
        p_dict = dict(p)
        p_dict["breakdown"] = json.loads(p_dict["breakdown"]) if p_dict.get("breakdown") else {}
        if not p_dict.get("avatar_bg"):
            p_dict["avatar_bg"] = "sky"
        if not p_dict.get("row_bg"):
            p_dict["row_bg"] = "default"
        participants.append(p_dict)
        
    reverse = (board.get("sort_direction") != 'asc')
    participants.sort(key=lambda x: x["score"], reverse=reverse)
    board["participants"] = participants
    
    cursor.execute("SELECT * FROM activity_log WHERE board_id = ? ORDER BY timestamp DESC LIMIT 20", (board_id,))
    board["activity_log"] = [dict(r) for r in cursor.fetchall()]
    
    conn.close()
    return board

def get_all_boards() -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT b.*, (SELECT COUNT(*) FROM participants WHERE board_id = b.id) as participant_count FROM boards b ORDER BY created_at DESC")
    rows = cursor.fetchall()
    boards = [dict(r) for r in rows]
    conn.close()
    return boards

def add_participant(board_id: str, name: str, team: str = '', avatar: str = '👤', initial_score: float = 0, breakdown: dict = None, avatar_bg: str = 'sky') -> Dict[str, Any]:
    conn = get_connection()
    cursor = conn.cursor()
    p_id = str(uuid.uuid4())[:8]
    now = _utc_now_iso()
    bk_json = json.dumps(breakdown or {})

    cursor.execute("""
    INSERT INTO participants (id, board_id, name, team, avatar, score, breakdown, avatar_bg, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (p_id, board_id, name, team, avatar, initial_score, bk_json, avatar_bg, now))
    
    cursor.execute("""
    INSERT INTO activity_log (id, board_id, message, timestamp)
    VALUES (?, ?, ?, ?)
    """, (str(uuid.uuid4())[:8], board_id, f"Добавлен ученик: {name}", now))

    conn.commit()
    conn.close()
    return {"id": p_id, "name": name, "score": initial_score, "team": team, "avatar": avatar, "avatar_bg": avatar_bg, "breakdown": breakdown or {}}

def update_score(board_id: str, participant_id: str, delta: Optional[float] = None, exact_score: Optional[float] = None, column_key: Optional[str] = None) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM participants WHERE id = ? AND board_id = ?", (participant_id, board_id))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None
    
    p = dict(row)
    breakdown = json.loads(p["breakdown"]) if p.get("breakdown") else {}
    old_score = float(p["score"] or 0)
    
    if column_key:
        curr_val = float(breakdown.get(column_key, 0))
        if exact_score is not None:
            new_val = max(0.0, float(exact_score))
        elif delta is not None:
            new_val = max(0.0, curr_val + float(delta))
        else:
            new_val = curr_val
        breakdown[column_key] = round(new_val, 2)
        new_score = sum(breakdown.values())
    else:
        if exact_score is not None:
            new_score = max(0.0, float(exact_score))
        elif delta is not None:
            new_score = max(0.0, old_score + float(delta))
        else:
            new_score = old_score
            
    new_score = round(new_score, 2)
    if new_score.is_integer():
        new_score = int(new_score)
        
    now = _utc_now_iso()
    cursor.execute("""
    UPDATE participants SET score = ?, breakdown = ? WHERE id = ?
    """, (new_score, json.dumps(breakdown), participant_id))
    
    diff = new_score - old_score
    diff_text = f"+{diff:g}" if diff > 0 else f"{diff:g}"
    cursor.execute("""
    INSERT INTO activity_log (id, board_id, message, timestamp)
    VALUES (?, ?, ?, ?)
    """, (str(uuid.uuid4())[:8], board_id, f"{p['name']}: {diff_text} (итог: {new_score})", now))
    
    conn.commit()
    conn.close()
    return {"id": participant_id, "name": p["name"], "score": new_score, "breakdown": breakdown, "old_score": old_score, "delta": diff}

def update_participant_profile(board_id: str, participant_id: str, name: str, avatar: str, score: float, team: str = '', avatar_bg: str = 'sky', row_bg: str = 'default') -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    clean_score = max(0.0, float(score))
    if clean_score.is_integer():
        clean_score = int(clean_score)

    cursor.execute("""
    UPDATE participants 
    SET name = ?, avatar = ?, score = ?, team = ?, avatar_bg = ?, row_bg = ?
    WHERE id = ? AND board_id = ?
    """, (name.strip(), avatar.strip(), clean_score, team.strip(), avatar_bg.strip(), row_bg.strip(), participant_id, board_id))
    
    success = cursor.rowcount > 0
    if success:
        cursor.execute("""
        INSERT INTO activity_log (id, board_id, message, timestamp)
        VALUES (?, ?, ?, ?)
        """, (str(uuid.uuid4())[:8], board_id, f"Профиль ученика обновлен: {name.strip()} ({clean_score})", _utc_now_iso()))
        conn.commit()
    conn.close()
    return get_participant(board_id, participant_id)

def get_participant(board_id: str, participant_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM participants WHERE id = ? AND board_id = ?", (participant_id, board_id))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    p = dict(row)
    p["breakdown"] = json.loads(p["breakdown"]) if p.get("breakdown") else {}
    if not p.get("avatar_bg"):
        p["avatar_bg"] = "sky"
    if not p.get("row_bg"):
        p["row_bg"] = "default"
    return p

def update_group_background(board_id: str, bg_theme: str) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE boards SET bg_theme = ? WHERE id = ?", (bg_theme, board_id))
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return success

def delete_participant(board_id: str, participant_id: str) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM participants WHERE id = ? AND board_id = ?", (participant_id, board_id))
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return success

def update_board_settings(board_id: str, title: str, description: str, metric_name: str, metric_unit: str, sort_direction: str, target_goal: float, theme: str) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE boards 
    SET title = ?, description = ?, metric_name = ?, metric_unit = ?, sort_direction = ?, target_goal = ?, theme = ?
    WHERE id = ?
    """, (title, description, metric_name, metric_unit, sort_direction, target_goal, theme, board_id))
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return success

def reset_all_scores(board_id: str) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE participants SET score = 0, breakdown = '{}' WHERE board_id = ?", (board_id,))
    cursor.execute("""
    INSERT INTO activity_log (id, board_id, message, timestamp)
    VALUES (?, ?, ?, ?)
    """, (str(uuid.uuid4())[:8], board_id, "Все баллы были сброшены", _utc_now_iso()))
    conn.commit()
    conn.close()
    return True

def delete_board(board_id: str) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM activity_log WHERE board_id = ?", (board_id,))
    cursor.execute("DELETE FROM participants WHERE board_id = ?", (board_id,))
    cursor.execute("DELETE FROM boards WHERE id = ?", (board_id,))
    conn.commit()
    conn.close()
    return True

def duplicate_board(source_board_id: str, new_title: Optional[str] = None, include_participants: bool = True, reset_scores: bool = True) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM boards WHERE id = ?", (source_board_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None
    source_b = dict(row)
    
    new_id = str(uuid.uuid4())[:8]
    title = new_title.strip() if new_title and new_title.strip() else f"{source_b['title']} (Копия)"
    now = _utc_now_iso()
    sk_token = str(uuid.uuid4())[:12]
    adm_token = str(uuid.uuid4())[:12]
    
    cursor.execute("""
    INSERT INTO boards (id, title, board_type, description, category, icon, card_theme, metric_name, metric_unit, sort_direction, target_goal, theme, columns_config, scorekeeper_token, admin_token, created_at, bg_theme)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        new_id,
        title,
        source_b.get("board_type") or "leaderboard",
        source_b.get("description") or "",
        source_b.get("category") or "general",
        source_b.get("icon") or "trophy",
        source_b.get("card_theme") or "blue",
        source_b.get("metric_name") or "Звезды",
        source_b.get("metric_unit") or "⭐",
        source_b.get("sort_direction") or "desc",
        source_b.get("target_goal") or 0,
        source_b.get("theme") or "purple",
        source_b.get("columns_config") or "[]",
        sk_token,
        adm_token,
        now,
        source_b.get("bg_theme") or "sky_blue"
    ))
    
    if include_participants:
        cursor.execute("SELECT * FROM participants WHERE board_id = ?", (source_board_id,))
        part_rows = cursor.fetchall()
        for p in part_rows:
            p_dict = dict(p)
            new_p_id = str(uuid.uuid4())[:8]
            score = 0 if reset_scores else (p_dict.get("score") or 0)
            breakdown = "{}" if reset_scores else (p_dict.get("breakdown") or "{}")
            cursor.execute("""
            INSERT INTO participants (id, board_id, name, team, avatar, score, breakdown, avatar_bg, row_bg, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                new_p_id,
                new_id,
                p_dict["name"],
                p_dict.get("team") or "",
                p_dict.get("avatar") or "👤",
                score,
                breakdown,
                p_dict.get("avatar_bg") or "sky",
                p_dict.get("row_bg") or "default",
                now
            ))
            
    cursor.execute("""
    INSERT INTO activity_log (id, board_id, message, timestamp)
    VALUES (?, ?, ?, ?)
    """, (str(uuid.uuid4())[:8], new_id, f"Группа создана дублированием из «{source_b['title']}»", now))
    
    conn.commit()
    conn.close()
    return get_board(new_id)

def update_group_info(board_id: str, title: str, description: str = '', card_theme: str = 'blue', icon: str = 'trophy', metric_name: str = 'Звезды', metric_unit: str = '⭐') -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE boards 
    SET title = ?, description = ?, card_theme = ?, icon = ?, metric_name = ?, metric_unit = ?
    WHERE id = ?
    """, (title.strip(), description.strip(), card_theme.strip(), icon.strip(), metric_name.strip(), metric_unit.strip(), board_id))
    success = cursor.rowcount > 0
    if success:
        cursor.execute("""
        INSERT INTO activity_log (id, board_id, message, timestamp)
        VALUES (?, ?, ?, ?)
        """, (str(uuid.uuid4())[:8], board_id, f"Параметры группы изменены: {title.strip()}", _utc_now_iso()))
        conn.commit()
    conn.close()
    return success

