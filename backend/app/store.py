"""SQLite persistence. Every function opens its own short-lived connection."""
import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

from . import config

IST = timezone(timedelta(hours=5, minutes=30))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  profile TEXT NOT NULL DEFAULT '{}',
  state TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  role TEXT NOT NULL,
  kind TEXT NOT NULL,
  text TEXT,
  media_path TEXT,
  payload TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_messages_user ON messages(user_id, created_at);
CREATE TABLE IF NOT EXISTS transactions (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  batch_id TEXT,
  kind TEXT NOT NULL,
  item TEXT,
  quantity REAL,
  unit_price REAL,
  amount REAL NOT NULL,
  credit_amount REAL NOT NULL DEFAULT 0,
  counterparty TEXT,
  category TEXT,
  txn_date TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending',
  source TEXT NOT NULL,
  note TEXT,
  evidence TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_txn_user ON transactions(user_id, txn_date);
CREATE TABLE IF NOT EXISTS products (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  name TEXT NOT NULL,
  price REAL,
  unit_cost REAL,
  components TEXT NOT NULL DEFAULT '[]',
  updated_at TEXT NOT NULL,
  UNIQUE(user_id, name)
);
CREATE TABLE IF NOT EXISTS consents (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  purpose TEXT NOT NULL,
  granted INTEGER NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS documents (
  user_id TEXT NOT NULL,
  kind TEXT NOT NULL,
  body TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, kind)
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id TEXT,
  kind TEXT NOT NULL,
  detail TEXT,
  created_at TEXT NOT NULL
);
"""

USER_TABLES = ("messages", "transactions", "products", "consents", "documents", "events")


def now() -> datetime:
    return datetime.now(IST)


def now_iso() -> str:
    return now().isoformat(timespec="milliseconds")


def today() -> str:
    return now().date().isoformat()


def new_id() -> str:
    return uuid.uuid4().hex[:12]


@contextmanager
def connect():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init() -> None:
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    config.MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    with connect() as c:
        c.executescript(SCHEMA)


# ---------------------------------------------------------------- users

def create_user() -> dict:
    user = {"id": new_id(), "profile": {}, "state": {}, "created_at": now_iso()}
    with connect() as c:
        c.execute("INSERT INTO users (id, created_at) VALUES (?, ?)", (user["id"], user["created_at"]))
    return user


def get_user(user_id: str) -> dict | None:
    with connect() as c:
        row = c.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row:
        return None
    return {"id": row["id"], "profile": json.loads(row["profile"]), "state": json.loads(row["state"]),
            "created_at": row["created_at"]}


def save_profile(user_id: str, profile: dict) -> None:
    with connect() as c:
        c.execute("UPDATE users SET profile = ? WHERE id = ?", (json.dumps(profile, ensure_ascii=False), user_id))


def save_state(user_id: str, state: dict) -> None:
    with connect() as c:
        c.execute("UPDATE users SET state = ? WHERE id = ?", (json.dumps(state, ensure_ascii=False), user_id))


def wipe_user(user_id: str) -> list[str]:
    """Delete everything stored for a user. Returns media file names so the caller can remove the files."""
    with connect() as c:
        media = [r["media_path"] for r in
                 c.execute("SELECT media_path FROM messages WHERE user_id = ? AND media_path IS NOT NULL", (user_id,))]
        ids = [r["id"] for r in c.execute("SELECT id FROM messages WHERE user_id = ?", (user_id,))]
        for table in USER_TABLES:
            c.execute(f"DELETE FROM {table} WHERE user_id = ?", (user_id,))
        c.execute("UPDATE users SET profile = '{}', state = '{}' WHERE id = ?", (user_id,))
    return media + [f"tts_{i}.mp3" for i in ids]


# ------------------------------------------------------------- messages

def _message(row: sqlite3.Row) -> dict:
    return {"id": row["id"], "user_id": row["user_id"], "role": row["role"], "kind": row["kind"],
            "text": row["text"], "media_path": row["media_path"], "payload": json.loads(row["payload"]),
            "created_at": row["created_at"]}


def add_message(user_id: str, role: str, kind: str, text: str | None = None, media_path: str | None = None,
                payload: dict | None = None) -> dict:
    msg = {"id": new_id(), "user_id": user_id, "role": role, "kind": kind, "text": text,
           "media_path": media_path, "payload": payload or {}, "created_at": now_iso()}
    with connect() as c:
        c.execute("INSERT INTO messages (id, user_id, role, kind, text, media_path, payload, created_at) "
                  "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                  (msg["id"], user_id, role, kind, text, media_path,
                   json.dumps(msg["payload"], ensure_ascii=False), msg["created_at"]))
    return msg


def update_message(message_id: str, text: str | None, payload: dict) -> None:
    with connect() as c:
        c.execute("UPDATE messages SET text = ?, payload = ? WHERE id = ?",
                  (text, json.dumps(payload, ensure_ascii=False), message_id))


def get_message(message_id: str) -> dict | None:
    with connect() as c:
        row = c.execute("SELECT * FROM messages WHERE id = ?", (message_id,)).fetchone()
    return _message(row) if row else None


def list_messages(user_id: str) -> list[dict]:
    with connect() as c:
        rows = c.execute("SELECT * FROM messages WHERE user_id = ? ORDER BY created_at, rowid", (user_id,)).fetchall()
    return [_message(r) for r in rows]


# --------------------------------------------------------- transactions

TXN_FIELDS = ("id", "user_id", "batch_id", "kind", "item", "quantity", "unit_price", "amount", "credit_amount",
              "counterparty", "category", "txn_date", "status", "source", "note", "evidence", "created_at")


def add_transactions(user_id: str, items: list[dict], source: str, status: str = "pending") -> str:
    """Insert a batch of already-normalised transactions. Returns the batch id."""
    batch_id = new_id()
    rows = [(new_id(), user_id, batch_id, it["kind"], it.get("item"), it.get("quantity"), it.get("unit_price"),
             it["amount"], it.get("credit_amount") or 0, it.get("counterparty"), it.get("category"),
             it.get("txn_date") or today(), status, source, it.get("note"), it.get("evidence"), now_iso())
            for it in items]
    with connect() as c:
        c.executemany(f"INSERT INTO transactions ({', '.join(TXN_FIELDS)}) VALUES ({', '.join('?' * len(TXN_FIELDS))})",
                      rows)
    return batch_id


def list_transactions(user_id: str) -> list[dict]:
    with connect() as c:
        rows = c.execute("SELECT * FROM transactions WHERE user_id = ? ORDER BY txn_date, created_at, rowid",
                         (user_id,)).fetchall()
    return [dict(r) for r in rows]


def list_batch(user_id: str, batch_id: str) -> list[dict]:
    with connect() as c:
        rows = c.execute("SELECT * FROM transactions WHERE user_id = ? AND batch_id = ? ORDER BY rowid",
                         (user_id, batch_id)).fetchall()
    return [dict(r) for r in rows]


def confirm_batch(user_id: str, batch_id: str) -> int:
    with connect() as c:
        cur = c.execute("UPDATE transactions SET status = 'confirmed' WHERE user_id = ? AND batch_id = ?",
                        (user_id, batch_id))
    return cur.rowcount


def delete_batch(user_id: str, batch_id: str) -> int:
    with connect() as c:
        cur = c.execute("DELETE FROM transactions WHERE user_id = ? AND batch_id = ?", (user_id, batch_id))
    return cur.rowcount


def delete_transaction(user_id: str, txn_id: str) -> int:
    with connect() as c:
        cur = c.execute("DELETE FROM transactions WHERE user_id = ? AND id = ?", (user_id, txn_id))
    return cur.rowcount


def clear_ledger(user_id: str) -> None:
    with connect() as c:
        c.execute("DELETE FROM transactions WHERE user_id = ?", (user_id,))
        c.execute("DELETE FROM products WHERE user_id = ?", (user_id,))
        c.execute("DELETE FROM documents WHERE user_id = ?", (user_id,))


def last_batch_id(user_id: str) -> str | None:
    with connect() as c:
        row = c.execute("SELECT batch_id FROM transactions WHERE user_id = ? AND source != 'demo' "
                        "ORDER BY created_at DESC, rowid DESC LIMIT 1", (user_id,)).fetchone()
    return row["batch_id"] if row else None


# ------------------------------------------------------------- products

def upsert_product(user_id: str, name: str, price: float | None = None, unit_cost: float | None = None,
                   components: list[dict] | None = None) -> None:
    """Create a product or update only the fields that are given."""
    with connect() as c:
        row = c.execute("SELECT * FROM products WHERE user_id = ? AND name = ?", (user_id, name)).fetchone()
        if row:
            c.execute("UPDATE products SET price = ?, unit_cost = ?, components = ?, updated_at = ? WHERE id = ?",
                      (price if price is not None else row["price"],
                       unit_cost if unit_cost is not None else row["unit_cost"],
                       json.dumps(components, ensure_ascii=False) if components is not None else row["components"],
                       now_iso(), row["id"]))
        else:
            c.execute("INSERT INTO products (id, user_id, name, price, unit_cost, components, updated_at) "
                      "VALUES (?, ?, ?, ?, ?, ?, ?)",
                      (new_id(), user_id, name, price, unit_cost,
                       json.dumps(components or [], ensure_ascii=False), now_iso()))


def list_products(user_id: str) -> list[dict]:
    with connect() as c:
        rows = c.execute("SELECT * FROM products WHERE user_id = ? ORDER BY name", (user_id,)).fetchall()
    return [{**dict(r), "components": json.loads(r["components"])} for r in rows]


# ------------------------------------------------- consents, docs, events

def add_consent(user_id: str, purpose: str, granted: bool) -> None:
    with connect() as c:
        c.execute("INSERT INTO consents (id, user_id, purpose, granted, created_at) VALUES (?, ?, ?, ?, ?)",
                  (new_id(), user_id, purpose, int(granted), now_iso()))


def list_consents(user_id: str) -> list[dict]:
    with connect() as c:
        rows = c.execute("SELECT purpose, granted, created_at FROM consents WHERE user_id = ? ORDER BY created_at",
                         (user_id,)).fetchall()
    return [{"purpose": r["purpose"], "granted": bool(r["granted"]), "created_at": r["created_at"]} for r in rows]


def save_document(user_id: str, kind: str, body: dict) -> None:
    with connect() as c:
        c.execute("INSERT INTO documents (user_id, kind, body, created_at) VALUES (?, ?, ?, ?) "
                  "ON CONFLICT(user_id, kind) DO UPDATE SET body = excluded.body, created_at = excluded.created_at",
                  (user_id, kind, json.dumps(body, ensure_ascii=False), now_iso()))


def get_document(user_id: str, kind: str) -> dict | None:
    with connect() as c:
        row = c.execute("SELECT body FROM documents WHERE user_id = ? AND kind = ?", (user_id, kind)).fetchone()
    return json.loads(row["body"]) if row else None


def log_event(user_id: str | None, kind: str, detail: str = "") -> None:
    with connect() as c:
        c.execute("INSERT INTO events (user_id, kind, detail, created_at) VALUES (?, ?, ?, ?)",
                  (user_id, kind, detail, now_iso()))


def event_counts(user_id: str) -> dict[str, int]:
    with connect() as c:
        rows = c.execute("SELECT kind, COUNT(*) AS n FROM events WHERE user_id = ? GROUP BY kind", (user_id,)).fetchall()
    return {r["kind"]: r["n"] for r in rows}
