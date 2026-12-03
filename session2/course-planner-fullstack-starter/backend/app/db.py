"""The whole SQLite schema and every query. Board queries always take the
user id, so a user can only ever touch their own board."""

import os
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CARD_TYPES = ("Lecture", "Lab", "Assignment", "Quiz")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS boards (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS columns (
    id INTEGER PRIMARY KEY,
    board_id INTEGER NOT NULL REFERENCES boards(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cards (
    id INTEGER PRIMARY KEY,
    column_id INTEGER NOT NULL REFERENCES columns(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    title TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('Lecture', 'Lab', 'Assignment', 'Quiz')),
    notes TEXT NOT NULL DEFAULT ''
);
"""

SAMPLE_BOARD = {
    "title": "Web Technologies (CS-301)",
    "columns": [
        ("Planned", [
            ("Introduction to React", "Lecture", "Components, props and state with a to-do list example."),
            ("Mini project brief", "Assignment", "Teams of three build a responsive department website."),
        ]),
        ("Preparing", [
            ("JavaScript and the DOM", "Lecture", "Selectors, events and event delegation, with live coding."),
            ("Lab 4: Form validation", "Lab", "HTML5 validation attributes plus custom JavaScript checks."),
        ]),
        ("Ready", [
            ("Quiz 2: CSS layout", "Quiz", "15 MCQs on Flexbox and Grid, 20 minutes."),
            ("Lab 3: Responsive layouts", "Lab", "Three-column page that collapses on mobile screens."),
        ]),
        ("Delivered", [
            ("HTTP request and response", "Lecture", "Methods, status codes and headers, shown in DevTools."),
            ("Assignment 1: Portfolio page", "Assignment", "Semantic HTML5 and CSS only. Due end of week 3."),
        ]),
        ("Reviewed", [
            ("Quiz 1: HTML basics", "Quiz", "Class average 7.4 out of 10. Revisit tables and forms."),
        ]),
    ],
}


def db_path() -> Path:
    return Path(os.environ.get("DB_PATH") or PROJECT_ROOT / "data" / "app.db")


def connect() -> sqlite3.Connection:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)
    conn.close()


# ---------- users and sessions ----------

def get_user_by_name(conn, username):
    return conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def create_user(conn, username, password_hash) -> int:
    return conn.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)", (username, password_hash)
    ).lastrowid


def set_password_hash(conn, user_id, password_hash):
    conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, user_id))


def create_session(conn, token_hash, user_id, expires_at):
    conn.execute(
        "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
        (token_hash, user_id, expires_at),
    )


def get_session_user(conn, token_hash, now):
    return conn.execute(
        "SELECT users.id, users.username FROM sessions JOIN users ON users.id = sessions.user_id "
        "WHERE sessions.token_hash = ? AND sessions.expires_at > ?",
        (token_hash, now),
    ).fetchone()


def delete_session(conn, token_hash):
    conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))


# ---------- board ----------

def _board_id(conn, user_id) -> int:
    """Return the user's board id, creating the sample board the first time."""
    row = conn.execute("SELECT id FROM boards WHERE user_id = ?", (user_id,)).fetchone()
    if row:
        return row["id"]
    board_id = conn.execute(
        "INSERT INTO boards (user_id, title) VALUES (?, ?)", (user_id, SAMPLE_BOARD["title"])
    ).lastrowid
    for col_pos, (name, cards) in enumerate(SAMPLE_BOARD["columns"]):
        column_id = conn.execute(
            "INSERT INTO columns (board_id, position, name) VALUES (?, ?, ?)",
            (board_id, col_pos, name),
        ).lastrowid
        for card_pos, (title, card_type, notes) in enumerate(cards):
            conn.execute(
                "INSERT INTO cards (column_id, position, title, type, notes) VALUES (?, ?, ?, ?, ?)",
                (column_id, card_pos, title, card_type, notes),
            )
    return board_id


def get_board(conn, user_id) -> dict:
    board_id = _board_id(conn, user_id)
    title = conn.execute("SELECT title FROM boards WHERE id = ?", (board_id,)).fetchone()["title"]
    columns = []
    for col in conn.execute(
        "SELECT id, name FROM columns WHERE board_id = ? ORDER BY position", (board_id,)
    ):
        cards = conn.execute(
            "SELECT id, title, type, notes FROM cards WHERE column_id = ? ORDER BY position",
            (col["id"],),
        ).fetchall()
        columns.append({"id": col["id"], "name": col["name"], "cards": [dict(c) for c in cards]})
    return {"title": title, "columns": columns}


def set_title(conn, user_id, title):
    conn.execute("UPDATE boards SET title = ? WHERE id = ?", (title, _board_id(conn, user_id)))


def _owns_column(conn, user_id, column_id) -> bool:
    return conn.execute(
        "SELECT 1 FROM columns WHERE id = ? AND board_id = ?", (column_id, _board_id(conn, user_id))
    ).fetchone() is not None


def _owned_card(conn, user_id, card_id):
    return conn.execute(
        "SELECT cards.id, cards.column_id FROM cards JOIN columns ON columns.id = cards.column_id "
        "WHERE cards.id = ? AND columns.board_id = ?",
        (card_id, _board_id(conn, user_id)),
    ).fetchone()


def rename_column(conn, user_id, column_id, name) -> bool:
    if not _owns_column(conn, user_id, column_id):
        return False
    conn.execute("UPDATE columns SET name = ? WHERE id = ?", (name, column_id))
    return True


def create_card(conn, user_id, column_id, title, card_type, notes):
    """Add a card at the end of the column. Returns the new id, or None if the column is not the user's."""
    if not _owns_column(conn, user_id, column_id):
        return None
    position = conn.execute(
        "SELECT COUNT(*) FROM cards WHERE column_id = ?", (column_id,)
    ).fetchone()[0]
    return conn.execute(
        "INSERT INTO cards (column_id, position, title, type, notes) VALUES (?, ?, ?, ?, ?)",
        (column_id, position, title, card_type, notes),
    ).lastrowid


def update_card(conn, user_id, card_id, fields: dict) -> bool:
    if not _owned_card(conn, user_id, card_id):
        return False
    allowed = {k: v for k, v in fields.items() if k in ("title", "type", "notes")}
    for key, value in allowed.items():
        conn.execute(f"UPDATE cards SET {key} = ? WHERE id = ?", (value, card_id))
    return True


def _renumber(conn, column_id, ordered_ids):
    for position, card_id in enumerate(ordered_ids):
        conn.execute(
            "UPDATE cards SET column_id = ?, position = ? WHERE id = ?", (column_id, position, card_id)
        )


def _card_ids(conn, column_id, exclude=None):
    rows = conn.execute(
        "SELECT id FROM cards WHERE column_id = ? ORDER BY position", (column_id,)
    ).fetchall()
    return [r["id"] for r in rows if r["id"] != exclude]


def move_card(conn, user_id, card_id, column_id, position=None) -> bool:
    """Move a card to position (counted without the moved card) in column; None means the end."""
    card = _owned_card(conn, user_id, card_id)
    if not card or not _owns_column(conn, user_id, column_id):
        return False
    source = card["column_id"]
    target_ids = _card_ids(conn, column_id, exclude=card_id)
    if position is None or position > len(target_ids):
        position = len(target_ids)
    target_ids.insert(position, card_id)
    _renumber(conn, column_id, target_ids)
    if source != column_id:
        _renumber(conn, source, _card_ids(conn, source))
    return True


def delete_card(conn, user_id, card_id) -> bool:
    card = _owned_card(conn, user_id, card_id)
    if not card:
        return False
    conn.execute("DELETE FROM cards WHERE id = ?", (card_id,))
    _renumber(conn, card["column_id"], _card_ids(conn, card["column_id"]))
    return True
