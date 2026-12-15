"""SQLite persistence for per-file token estimates."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable, List, Sequence, Tuple

SCHEMA = """
CREATE TABLE IF NOT EXISTS estimates (
    path TEXT NOT NULL,
    model TEXT NOT NULL,
    tokens INTEGER NOT NULL,
    PRIMARY KEY (path, model)
);
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    model TEXT NOT NULL,
    root TEXT NOT NULL,
    total INTEGER NOT NULL
);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    """Open the database and make sure both tables exist."""
    conn = sqlite3.connect(str(db_path))
    conn.executescript(SCHEMA)
    return conn


def record_run(
    conn: sqlite3.Connection,
    model: str,
    root: Path,
    rows: Sequence[Tuple[str, int]],
) -> int:
    """Upsert per-file rows, append a run row, and return the total."""
    conn.executemany(
        "INSERT INTO estimates(path, model, tokens) VALUES(?, ?, ?) "
        "ON CONFLICT(path, model) DO UPDATE SET tokens=excluded.tokens",
        [(path, model, tokens) for path, tokens in rows],
    )
    total = sum(tokens for _, tokens in rows)
    conn.execute(
        "INSERT INTO runs(model, root, total) VALUES(?, ?, ?)",
        (model, str(root), total),
    )
    conn.commit()
    return total


def totals_by_model(conn: sqlite3.Connection) -> List[Tuple[str, int]]:
    """Sum stored estimates per model, ordered by model name."""
    cur = conn.execute(
        "SELECT model, SUM(tokens) FROM estimates GROUP BY model ORDER BY model"
    )
    return [(model, int(total)) for model, total in cur.fetchall()]


def run_history(conn: sqlite3.Connection, limit: int = 20) -> List[Tuple[int, str, int]]:
    """Most recent runs as (id, model, total) tuples."""
    cur = conn.execute(
        "SELECT id, model, total FROM runs ORDER BY id DESC LIMIT ?", (limit,)
    )
    return [(int(rid), model, int(total)) for rid, model, total in cur.fetchall()]
