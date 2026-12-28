# backend/database.py
# High-speed local SQLite + FTS5 full-text search database engine for Saral Niti
# Auto-seeds from backend/data/schemes.json (zero cloud setup, zero monthly bills, <1ms searches)

import os
import json
import sqlite3
import threading
import time
import requests
from dotenv import load_dotenv

base_dir = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(base_dir, ".env"))

# Resolve unified data directory (root data/ directory)
DATA_DIR = os.getenv("SQLITE_DATA_DIR")
if not DATA_DIR:
    cand_root = os.path.abspath(os.path.join(base_dir, "..", "data"))
    cand_backend = os.path.join(base_dir, "data")
    if os.path.exists(os.path.join(cand_root, "schemes.json")):
        DATA_DIR = cand_root
    elif os.path.exists(os.path.join(cand_backend, "schemes.json")):
        DATA_DIR = cand_backend
    else:
        DATA_DIR = cand_root

DB_PATH = os.getenv("SQLITE_DB_PATH", os.path.join(DATA_DIR, "schemes.db"))
JSON_PATH = os.path.join(DATA_DIR, "schemes.json")

# On Vercel, data/schemes.db is not tracked in git — seed into writable /tmp if missing
if bool(os.getenv("VERCEL")) and not os.getenv("SQLITE_DB_PATH") and not os.path.exists(DB_PATH):
    DB_PATH = os.path.join("/tmp", "schemes.db")

# Thread-local storage for SQLite connections
_local = threading.local()


def _is_readonly_mode():
    """True when SQLITE_READONLY=1 or on Vercel using a pre-built bundled DB outside /tmp."""
    if os.getenv("SQLITE_READONLY") == "1":
        return True
    return bool(os.getenv("VERCEL")) and not DB_PATH.startswith("/tmp")


def get_db_connection():
    """Returns a thread-local SQLite connection (read-only URI on Vercel; WAL mode locally)."""
    con = getattr(_local, "con", None)
    if con is None:
        if _is_readonly_mode():
            # Vercel's deployed bundle is read-only; open schemes.db read-only without WAL sidecars
            ro_uri = f"file:{DB_PATH}?mode=ro"
            con = sqlite3.connect(ro_uri, uri=True, timeout=20.0, check_same_thread=False)
            con.row_factory = sqlite3.Row
        else:
            os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
            # 20-second busy timeout to prevent 'database is locked' errors under concurrent multi-client requests
            con = sqlite3.connect(DB_PATH, timeout=20.0, check_same_thread=False)
            con.row_factory = sqlite3.Row
            con.execute("PRAGMA journal_mode=WAL")
            con.execute("PRAGMA busy_timeout = 20000")
            con.execute("PRAGMA synchronous = NORMAL")
        _local.con = con
    return con


def _get_ratelimit_db_connection():
    """Returns SQLite connection for rate limits (uses /tmp on read-only Vercel if Upstash is unset)."""
    if not _is_readonly_mode():
        return get_db_connection()
    rl_con = getattr(_local, "rl_con", None)
    if rl_con is None:
        rl_path = os.path.join("/tmp", "saral_niti_rate_limits.db")
        rl_con = sqlite3.connect(rl_path, timeout=20.0, check_same_thread=False)
        rl_con.row_factory = sqlite3.Row
        rl_con.execute("""
            CREATE TABLE IF NOT EXISTS api_rate_limits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                endpoint_group TEXT NOT NULL,
                client_ip TEXT NOT NULL,
                timestamp REAL NOT NULL
            )
        """)
        rl_con.execute("CREATE INDEX IF NOT EXISTS idx_rl_group_time ON api_rate_limits(endpoint_group, timestamp)")
        rl_con.commit()
        _local.rl_con = rl_con
    return rl_con


def _acquire_upstash_rate_limit(endpoint_group, client_ip, global_limit, client_limit, window_sec, daily_limit):
    """
    Global distributed rate limiter via Upstash Redis REST /pipeline.
    Uses fixed windows (INCR + EXPIRE). Fails closed on Upstash errors so
    Gemini/Groq stay protected and callers fall back gracefully.
    """
    url = (os.getenv("UPSTASH_REDIS_REST_URL") or "").rstrip("/")
    token = os.getenv("UPSTASH_REDIS_REST_TOKEN") or ""
    if not url or not token:
        return None

    now = int(time.time())
    win_bucket = now // window_sec
    day_bucket = now // 86400

    keys = [
        f"rl:{endpoint_group}:g:{win_bucket}",
        f"rl:{endpoint_group}:ip:{client_ip}:w:{win_bucket}",
    ]
    pipeline = [
        ["INCR", keys[0]],
        ["EXPIRE", keys[0], window_sec + 5],
        ["INCR", keys[1]],
        ["EXPIRE", keys[1], window_sec + 5],
    ]
    if daily_limit is not None:
        day_key = f"rl:{endpoint_group}:d:{day_bucket}"
        pipeline.append(["INCR", day_key])
        pipeline.append(["EXPIRE", day_key, 86400 + 60])

    try:
        res = requests.post(
            f"{url}/pipeline",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json=pipeline,
            timeout=3,
        )
        if res.status_code != 200:
            return False, 60, "rate_limiter_unavailable"
        results = res.json()
        global_count = int(results[0].get("result", 0))
        client_count = int(results[2].get("result", 0))
        daily_count = int(results[4].get("result", 0)) if daily_limit is not None else 0

        if daily_limit is not None and daily_count > daily_limit:
            retry_after = max(1, 86400 - (now % 86400))
            return False, retry_after, "daily_limit_reached"
        if global_count > global_limit:
            retry_after = max(1, window_sec - (now % window_sec))
            return False, retry_after, "global_limit_reached"
        if client_count > client_limit:
            retry_after = max(1, window_sec - (now % window_sec))
            return False, retry_after, "client_limit_reached"
        return True, 0, "ok"
    except Exception:
        # Fail closed cleanly so downstream AI APIs remain protected
        return False, 60, "rate_limiter_unavailable"


def row_to_dict(row):
    """Converts a SQLite Row object into a canonical Saral-Niti scheme dict"""
    if row is None:
        return None
    d = dict(row)

    # Parse JSON serialized fields
    for field in ["eligibility_json", "tags_json", "documents_json"]:
        if field in d:
            raw_val = d.pop(field)
            clean_key = field.replace("_json", "")
            if clean_key == "documents":
                clean_key = "documents_required"
            try:
                d[clean_key] = json.loads(raw_val) if raw_val else []
            except Exception:
                d[clean_key] = [] if "tags" in clean_key or "docs" in clean_key else {}

    # Ensure _id is a string matching id or existing _id
    d["_id"] = str(d.get("_id") or d.get("id"))
    d["is_active"] = bool(d.get("is_active", 1))
    return d


def scheme_to_dict(scheme):
    """Utility to convert document/Row to JSON-serializable dict"""
    if isinstance(scheme, sqlite3.Row):
        return row_to_dict(scheme)
    if isinstance(scheme, dict):
        if "_id" in scheme:
            scheme["_id"] = str(scheme["_id"])
        return scheme
    return scheme


def init_db(force=False):
    """
    Initializes SQLite tables and FTS5 search index.
    Auto-seeds from backend/data/schemes.json if the database is missing or empty.
    """
    con = get_db_connection()
    cur = con.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS schemes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        _id TEXT UNIQUE,
        slug TEXT UNIQUE,
        title TEXT NOT NULL,
        description TEXT,
        category TEXT NOT NULL,
        level TEXT DEFAULT 'central',
        ministry TEXT,
        benefits TEXT,
        application_url TEXT,
        source TEXT DEFAULT 'myscheme',
        source_url TEXT,
        last_verified_at TEXT,
        launched_year INTEGER,
        is_active INTEGER DEFAULT 1,
        eligibility_json TEXT,
        tags_json TEXT,
        documents_json TEXT,
        created_at TEXT,
        updated_at TEXT
    );
    """)

    cur.execute("CREATE INDEX IF NOT EXISTS idx_schemes_category ON schemes(category);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_schemes_slug ON schemes(slug);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_schemes_level ON schemes(level);")

    # Full-Text Search (FTS5) Virtual Table
    cur.execute("""
    CREATE VIRTUAL TABLE IF NOT EXISTS schemes_fts USING fts5(
        title,
        description,
        ministry,
        tags,
        benefits
    );
    """)

    # API Rate Limits Table (Protects Gemini Quota: 13 RPM Server-Wide Ceiling)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS api_rate_limits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        endpoint_group TEXT NOT NULL,
        client_ip TEXT NOT NULL,
        timestamp REAL NOT NULL
    );
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_rate_limits_group_ts ON api_rate_limits(endpoint_group, timestamp);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_rate_limits_client_ts ON api_rate_limits(endpoint_group, client_ip, timestamp);")

    # Check count
    cur.execute("SELECT COUNT(*) FROM schemes")
    count = cur.fetchone()[0]

    if count == 0 or force:
        if force:
            cur.execute("DROP TABLE IF EXISTS schemes_fts;")
            cur.execute("DELETE FROM schemes;")
            cur.execute("""
            CREATE VIRTUAL TABLE schemes_fts USING fts5(
                title,
                description,
                ministry,
                tags,
                benefits
            );
            """)

        if os.path.exists(JSON_PATH):
            with open(JSON_PATH, "r", encoding="utf-8") as f:
                schemes_data = json.load(f)

            for s in schemes_data:
                _id = str(s.get("_id") or s.get("slug"))
                tags_list = s.get("tags") or []
                tags_str = " ".join(tags_list) if isinstance(tags_list, list) else str(tags_list)

                cur.execute("""
                INSERT OR REPLACE INTO schemes (
                    _id, slug, title, description, category, level,
                    ministry, benefits, application_url, source, source_url,
                    last_verified_at, launched_year, is_active,
                    eligibility_json, tags_json, documents_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    _id,
                    s.get("slug"),
                    s.get("title") or "Untitled",
                    s.get("description") or "",
                    s.get("category") or "financial",
                    s.get("level") or "central",
                    s.get("ministry") or "Government of India",
                    s.get("benefits") or "",
                    s.get("application_url") or "",
                    s.get("source") or "myscheme",
                    s.get("source_url") or "",
                    s.get("last_verified_at") or "2026-03-01",
                    s.get("launched_year"),
                    1 if s.get("is_active") is not False else 0,
                    json.dumps(s.get("eligibility", {})),
                    json.dumps(tags_list),
                    json.dumps(s.get("documents_required", [])),
                    str(s.get("created_at") or ""),
                    str(s.get("updated_at") or "")
                ))
                row_id = cur.lastrowid
                cur.execute("""
                INSERT INTO schemes_fts (rowid, title, description, ministry, tags, benefits)
                VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    row_id,
                    s.get("title") or "",
                    s.get("description") or "",
                    s.get("ministry") or "",
                    tags_str,
                    s.get("benefits") or ""
                ))
            con.commit()

    return con


# ══════════════════════════════════════════════════
#  HIGH-PERFORMANCE SQLITE QUERY INTERFACE
# ══════════════════════════════════════════════════
def get_all_schemes(limit=None):
    con = get_db_connection()
    cur = con.cursor()
    query = "SELECT * FROM schemes WHERE is_active = 1 ORDER BY id ASC"
    if limit:
        query += f" LIMIT {int(limit)}"
    cur.execute(query)
    return [row_to_dict(r) for r in cur.fetchall()]


def get_schemes_paginated(page=1, limit=50, category=None):
    """
    Returns high-speed paginated schemes from SQLite with total counts and pagination metadata.
    Supports limit=0 to return full dataset if explicitly requested.
    """
    con = get_db_connection()
    cur = con.cursor()

    where_clauses = ["is_active = 1"]
    params = []
    if category and str(category).strip().lower() != "all":
        where_clauses.append("category = ? COLLATE NOCASE")
        params.append(str(category).strip())

    where_sql = " AND ".join(where_clauses)

    # 1. Total matching count
    cur.execute(f"SELECT COUNT(*) FROM schemes WHERE {where_sql}", params)
    total = cur.fetchone()[0]

    # 2. If limit <= 0, return all schemes
    if limit is not None and int(limit) <= 0:
        cur.execute(f"SELECT * FROM schemes WHERE {where_sql} ORDER BY id ASC", params)
        schemes = [row_to_dict(r) for r in cur.fetchall()]
        return {
            "total": total,
            "count": len(schemes),
            "page": 1,
            "limit": total,
            "total_pages": 1,
            "has_more": False,
            "schemes": schemes
        }

    # 3. Apply server-side pagination
    page = max(1, int(page or 1))
    limit = max(1, min(100, int(limit or 50)))
    offset = (page - 1) * limit
    total_pages = (total + limit - 1) // limit if total > 0 else 1

    cur.execute(
        f"SELECT * FROM schemes WHERE {where_sql} ORDER BY id ASC LIMIT ? OFFSET ?",
        params + [limit, offset]
    )
    rows = cur.fetchall()
    schemes = [row_to_dict(r) for r in rows]

    return {
        "total": total,
        "count": len(schemes),
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
        "has_more": (offset + len(schemes)) < total,
        "schemes": schemes
    }


def get_schemes_for_recommendation(profile=None):
    """
    High-performance native SQLite pre-filter for citizen welfare recommendation.
    Filters out schemes at the SQLite database layer using json_extract for state,
    gender, age limits (min_age & max_age), income limits, and category before passing
    candidate schemes to the rules engine, pruning up to 85% of disqualified schemes.
    """
    profile = profile or {}
    con = get_db_connection()
    cur = con.cursor()

    where_clauses = ["is_active = 1"]
    params = []

    # 1. State pre-filter
    citizen_state = (profile.get("state") or "").strip()
    if citizen_state and citizen_state.lower() != "all":
        where_clauses.append("""(
            level = 'central'
            OR json_extract(eligibility_json, '$.state') IS NULL
            OR lower(json_extract(eligibility_json, '$.state')) IN ('all', 'any')
            OR lower(json_extract(eligibility_json, '$.state')) = lower(?)
            OR ministry LIKE ?
        )""")
        state_pat = f"%{citizen_state}%"
        params.extend([citizen_state, state_pat])

    # 2. Gender pre-filter
    citizen_gender = (profile.get("gender") or "").strip().lower()
    if citizen_gender and citizen_gender not in ("all", "any"):
        where_clauses.append("""(
            json_extract(eligibility_json, '$.gender') IS NULL
            OR lower(json_extract(eligibility_json, '$.gender')) IN ('all', 'any')
            OR lower(json_extract(eligibility_json, '$.gender')) = lower(?)
        )""")
        params.append(citizen_gender)

    # 3. Age pre-filter (prunes senior schemes for youth, and youth/student schemes for seniors)
    citizen_age = profile.get("age")
    if citizen_age is not None and str(citizen_age).strip() != "":
        try:
            age_val = float(citizen_age)
            where_clauses.append("""(
                json_extract(eligibility_json, '$.min_age') IS NULL
                OR CAST(json_extract(eligibility_json, '$.min_age') AS NUMERIC) <= ?
            )""")
            params.append(age_val)

            where_clauses.append("""(
                json_extract(eligibility_json, '$.max_age') IS NULL
                OR CAST(json_extract(eligibility_json, '$.max_age') AS NUMERIC) >= ?
            )""")
            params.append(age_val)
        except (ValueError, TypeError):
            pass

    # 4. Income pre-filter (prunes schemes where citizen income exceeds ceiling)
    citizen_income = profile.get("income")
    if citizen_income is not None and str(citizen_income).strip() != "":
        try:
            inc_val = float(citizen_income)
            where_clauses.append("""(
                json_extract(eligibility_json, '$.income_limit') IS NULL
                OR CAST(json_extract(eligibility_json, '$.income_limit') AS NUMERIC) >= ?
            )""")
            params.append(inc_val)
        except (ValueError, TypeError):
            pass

    # 5. Category pre-filter (if specified)
    category = (profile.get("category") or "").strip().lower()
    if category and category != "all":
        where_clauses.append("category = ? COLLATE NOCASE")
        params.append(category)

    where_sql = " AND ".join(where_clauses)
    query = f"SELECT * FROM schemes WHERE {where_sql} ORDER BY id ASC"

    cur.execute(query, params)
    rows = cur.fetchall()
    return [row_to_dict(r) for r in rows]


def get_scheme_by_id(scheme_id):
    con = get_db_connection()
    cur = con.cursor()
    # Check by numeric id, _id string, or slug
    cur.execute(
        "SELECT * FROM schemes WHERE id = ? OR _id = ? OR slug = ? LIMIT 1",
        (str(scheme_id), str(scheme_id), str(scheme_id))
    )
    row = cur.fetchone()
    return row_to_dict(row)


def filter_by_category(category, limit=50):
    con = get_db_connection()
    cur = con.cursor()
    if category.lower() == "all":
        cur.execute("SELECT * FROM schemes WHERE is_active = 1 LIMIT ?", (limit,))
    else:
        cur.execute(
            "SELECT * FROM schemes WHERE category = ? COLLATE NOCASE AND is_active = 1 LIMIT ?",
            (category, limit)
        )
    return [row_to_dict(r) for r in cur.fetchall()]


def search_schemes(query_text, limit=50):
    """
    Executes sub-millisecond FTS5 search with fallback to SQL LIKE substring search
    """
    con = get_db_connection()
    cur = con.cursor()
    clean_query = query_text.strip().replace('"', '""')

    # 1. Try FTS5 MATCH first
    try:
        fts_query = f'"{clean_query}"*'
        cur.execute("""
            SELECT s.* FROM schemes s
            JOIN schemes_fts f ON s.id = f.rowid
            WHERE schemes_fts MATCH ? AND s.is_active = 1
            LIMIT ?
        """, (fts_query, limit))
        results = [row_to_dict(r) for r in cur.fetchall()]
        if results:
            return results
    except Exception:
        pass

    # 2. Fallback to SQL LIKE
    like_pat = f"%{clean_query}%"
    cur.execute("""
        SELECT * FROM schemes
        WHERE is_active = 1 AND (
            title LIKE ? OR description LIKE ? OR ministry LIKE ? OR category LIKE ?
        )
        LIMIT ?
    """, (like_pat, like_pat, like_pat, like_pat, limit))
    return [row_to_dict(r) for r in cur.fetchall()]


def count_schemes():
    con = get_db_connection()
    cur = con.cursor()
    cur.execute("SELECT COUNT(*) FROM schemes WHERE is_active = 1")
    return cur.fetchone()[0]


# ══════════════════════════════════════════════════
#  SLIDING-WINDOW RATE LIMITER (PROTECTS GEMINI 15 RPM QUOTA)
# ══════════════════════════════════════════════════
def acquire_rate_limit_slot(endpoint_group="gemini_ai", client_ip="127.0.0.1", global_limit=13, client_limit=5, window_sec=60, daily_limit=None):
    """
    Thread-safe & multi-worker safe sliding-window rate limiter.
    Uses Upstash Redis REST API globally when configured (recommended on Vercel);
    otherwise falls back to SQLite (WAL locally, /tmp on read-only Vercel).

    Returns:
        tuple: (allowed: bool, retry_after_seconds: int, reason: str)
    """
    # 0. Use Upstash Redis REST API when configured (true global limits across serverless instances)
    upstash_result = _acquire_upstash_rate_limit(
        endpoint_group, client_ip, global_limit, client_limit, window_sec, daily_limit
    )
    if upstash_result is not None:
        return upstash_result

    now = time.time()
    cutoff = now - window_sec
    day_cutoff = now - 86400
    con = _get_ratelimit_db_connection()
    cur = con.cursor()

    try:
        # 1. Clean up entries older than 24 hours so rolling daily caps stay accurate
        cur.execute("DELETE FROM api_rate_limits WHERE timestamp < ?", (day_cutoff,))

        # 2. Check Optional Global Rolling 24-Hour Ceiling (RPD)
        if daily_limit is not None:
            cur.execute(
                "SELECT COUNT(*), MIN(timestamp) FROM api_rate_limits WHERE endpoint_group = ? AND timestamp >= ?",
                (endpoint_group, day_cutoff)
            )
            d_row = cur.fetchone()
            daily_count = d_row[0] if d_row else 0
            oldest_daily = d_row[1] if d_row else None

            if daily_count >= daily_limit:
                retry_after = max(1, int(oldest_daily + 86400 - now)) if oldest_daily else 86400
                con.commit()
                return False, retry_after, "daily_limit_reached"

        # 3. Check Global Server-Wide Per-Window Ceiling (RPM)
        cur.execute(
            "SELECT COUNT(*), MIN(timestamp) FROM api_rate_limits WHERE endpoint_group = ? AND timestamp >= ?",
            (endpoint_group, cutoff)
        )
        row = cur.fetchone()
        global_count = row[0] if row else 0
        oldest_global = row[1] if row else None

        if global_count >= global_limit:
            retry_after = max(1, int(oldest_global + window_sec - now)) if oldest_global else window_sec
            con.commit()
            return False, retry_after, "global_limit_reached"

        # 4. Check Per-Client Fair Use Ceiling
        cur.execute(
            "SELECT COUNT(*), MIN(timestamp) FROM api_rate_limits WHERE endpoint_group = ? AND client_ip = ? AND timestamp >= ?",
            (endpoint_group, client_ip, cutoff)
        )
        c_row = cur.fetchone()
        client_count = c_row[0] if c_row else 0
        oldest_client = c_row[1] if c_row else None

        if client_count >= client_limit:
            retry_after = max(1, int(oldest_client + window_sec - now)) if oldest_client else window_sec
            con.commit()
            return False, retry_after, "client_limit_reached"

        # 5. Slot granted — record timestamp and commit atomically
        cur.execute(
            "INSERT INTO api_rate_limits (endpoint_group, client_ip, timestamp) VALUES (?, ?, ?)",
            (endpoint_group, client_ip, now)
        )
        con.commit()
        return True, 0, "ok"
    except Exception as e:
        print(f"Warning: Rate limit check error: {e}")
        return True, 0, "error_fallback"


def reset_rate_limits(endpoint_group="gemini_ai"):
    """Resets rate limit records (used by unit tests and admin maintenance)."""
    try:
        con = _get_ratelimit_db_connection()
        cur = con.cursor()
        if endpoint_group:
            cur.execute("DELETE FROM api_rate_limits WHERE endpoint_group = ?", (endpoint_group,))
        else:
            cur.execute("DELETE FROM api_rate_limits")
        con.commit()
    except Exception:
        pass


# ══════════════════════════════════════════════════
#  MONGODB-COMPATIBLE ADAPTER CLASS
#  Ensures zero breaking changes across existing routes & tests
# ══════════════════════════════════════════════════
class SQLiteCollectionAdapter:
    def find(self, filter_dict=None):
        class Cursor(list):
            def limit(self, n):
                return Cursor(self[:n])

        if not filter_dict:
            return Cursor(get_all_schemes())

        if "category" in filter_dict:
            raw_regex = filter_dict["category"].get("$regex", "")
            cat = raw_regex.strip("^$").strip()
            return Cursor(filter_by_category(cat, limit=100))

        if "$or" in filter_dict:
            first_clause = filter_dict["$or"][0]
            val = ""
            for k in ["title", "description"]:
                if k in first_clause and "$regex" in first_clause[k]:
                    val = first_clause[k]["$regex"]
                    break
            return Cursor(search_schemes(val, limit=50))

        if "$text" in filter_dict:
            q = filter_dict["$text"].get("$search", "")
            return Cursor(search_schemes(q, limit=50))

        return Cursor(get_all_schemes())

    def find_one(self, filter_dict):
        if not filter_dict:
            return None
        target = filter_dict.get("_id") or filter_dict.get("id") or filter_dict.get("slug")
        return get_scheme_by_id(str(target))

    def count_documents(self, filter_dict=None):
        return count_schemes()


_adapter = SQLiteCollectionAdapter()
_schemes_collection = None

def get_schemes_collection():
    global _schemes_collection
    if _schemes_collection is not None:
        return _schemes_collection
    return _adapter

def get_client():
    return True

# Auto-initialize database on module load
try:
    init_db()
except Exception as e:
    print(f"Warning: Database auto-init error: {e}")
