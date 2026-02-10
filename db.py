import sqlite3, json
from datetime import datetime

DB_PATH = "dnd_agent.db"

def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS campaigns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        created_at TEXT NOT NULL
    )""")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        campaign_id INTEGER NOT NULL,
        created_at TEXT NOT NULL,
        raw_notes TEXT NOT NULL,
        recap_json TEXT NOT NULL
    )""")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS memory_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        campaign_id INTEGER NOT NULL,
        kind TEXT NOT NULL,
        key TEXT NOT NULL,
        content_json TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        UNIQUE(campaign_id, kind, key)
    )""")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS usage_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        campaign_id INTEGER,
        kind TEXT NOT NULL,              -- recap / encounter / consistency / etc
        model TEXT NOT NULL,
        input_tokens INTEGER,
        output_tokens INTEGER,
        total_tokens INTEGER,
        cost_usd REAL,
        meta_json TEXT,
        created_at TEXT NOT NULL
    )""")


    conn.commit()
    conn.close()

def create_campaign(name):
    conn = get_conn()
    conn.execute(
        "INSERT INTO campaigns VALUES (NULL, ?, ?)",
        (name, datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()

def list_campaigns():
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, name FROM campaigns ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return rows

def save_session(campaign_id, notes, recap_dict):
    conn = get_conn()
    conn.execute(
        "INSERT INTO sessions VALUES (NULL, ?, ?, ?, ?)",
        (campaign_id, datetime.utcnow().isoformat(), notes, json.dumps(recap_dict))
    )
    conn.commit()
    conn.close()

def list_sessions(campaign_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT created_at, recap_json FROM sessions WHERE campaign_id=? ORDER BY created_at DESC",
        (campaign_id,)
    ).fetchall()
    conn.close()
    return rows

def upsert_memory_item(campaign_id, kind, key, content_dict):
    conn = get_conn()
    conn.execute("""
        INSERT INTO memory_items VALUES (NULL, ?, ?, ?, ?, ?)
        ON CONFLICT(campaign_id, kind, key)
        DO UPDATE SET content_json=excluded.content_json, updated_at=excluded.updated_at
    """, (campaign_id, kind, key, json.dumps(content_dict), datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()

def load_memory(campaign_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT kind, key, content_json FROM memory_items WHERE campaign_id=?",
        (campaign_id,)
    ).fetchall()
    conn.close()

    memory = {}
    for kind, key, content in rows:
        memory.setdefault(kind, {})[key] = json.loads(content)
    return memory

def log_usage(campaign_id, kind, model, input_tokens, output_tokens, total_tokens, cost_usd, meta=None):
    import json
    from datetime import datetime
    conn = get_conn()
    conn.execute(
        """INSERT INTO usage_logs
           (campaign_id, kind, model, input_tokens, output_tokens, total_tokens, cost_usd, meta_json, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            campaign_id,
            kind,
            model,
            input_tokens,
            output_tokens,
            total_tokens,
            cost_usd,
            json.dumps(meta or {}),
            datetime.utcnow().isoformat(),
        )
    )
    conn.commit()
    conn.close()

def list_usage(campaign_id=None, limit=200):
    conn = get_conn()
    if campaign_id is None:
        rows = conn.execute(
            """SELECT created_at, kind, model, input_tokens, output_tokens, total_tokens, cost_usd
               FROM usage_logs ORDER BY created_at DESC LIMIT ?""",
            (limit,)
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT created_at, kind, model, input_tokens, output_tokens, total_tokens, cost_usd
               FROM usage_logs WHERE campaign_id=? ORDER BY created_at DESC LIMIT ?""",
            (campaign_id, limit)
        ).fetchall()
    conn.close()
    return rows

