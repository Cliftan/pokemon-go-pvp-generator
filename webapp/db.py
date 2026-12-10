"""Database helpers for the PvP Team Generator web app.

Two backends behind one interface, no ORM, so the schema is easy
to read in a portfolio review:
- SQLite (default, local dev): plain sqlite3, file at
  app.config["DATABASE"].
- Postgres (production on Render): when the DATABASE_URL env var
  is set — a Neon project — connect with psycopg. Render's free
  tier wipes the server's disk on every deploy, which used to
  delete every account and uploaded box with it; Postgres lives
  outside the server, so deploys never touch user data.

The app keeps writing `?` placeholders; the Postgres connection
translates them to `%s` on the way in, so no query in app.py
needed changing for the move.

Tables:
  users        - one row per account. Passwords are hashed, never stored.
  saved_teams  - one row per saved team, always tied to a user_id.
  box_pokemon  - one row per Pokemon in a user's box, tied to a user_id.

Every query that reads a user's teams or box filters on user_id,
so one user can never see another user's data.
"""
import os
import sqlite3

from flask import current_app, g

try:
    import psycopg
    from psycopg.rows import dict_row

    _HAVE_PSYCOPG = True
except ImportError:  # pragma: no cover - local dev without psycopg
    psycopg = None
    _HAVE_PSYCOPG = False

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS saved_teams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    name TEXT NOT NULL,
    format_key TEXT NOT NULL,
    style TEXT NOT NULL,
    lead_json TEXT NOT NULL,
    switch_json TEXT NOT NULL,
    closer_json TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS box_pokemon (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    species_name TEXT NOT NULL,
    species_id TEXT NOT NULL DEFAULT '',
    cp INTEGER,
    form TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_saved_teams_user ON saved_teams(user_id);
CREATE INDEX IF NOT EXISTS idx_box_user ON box_pokemon(user_id);
"""

# Same tables for Postgres: AUTOINCREMENT becomes an identity
# column and datetime('now') becomes now(). Everything else —
# including CREATE INDEX IF NOT EXISTS — is the same.
SCHEMA_PG = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS saved_teams (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    name TEXT NOT NULL,
    format_key TEXT NOT NULL,
    style TEXT NOT NULL,
    lead_json TEXT NOT NULL,
    switch_json TEXT NOT NULL,
    closer_json TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS box_pokemon (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    species_name TEXT NOT NULL,
    species_id TEXT NOT NULL DEFAULT '',
    cp INTEGER,
    form TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_saved_teams_user ON saved_teams(user_id);
CREATE INDEX IF NOT EXISTS idx_box_user ON box_pokemon(user_id);
"""

if _HAVE_PSYCOPG:
    from psycopg import errors as _pg_errors

    # Duplicate-username check in app.py catches this; it must
    # cover both backends.
    IntegrityError = (sqlite3.IntegrityError, _pg_errors.UniqueViolation)
else:
    IntegrityError = (sqlite3.IntegrityError,)


def _database_url():
    """Neon connection string, when the app is running on Render."""
    return os.environ.get("DATABASE_URL")


class _PgConnection:
    """Thin wrapper around a psycopg connection so the app can keep
    using sqlite-style `?` placeholders and
    .execute(...).fetchone() / .fetchall(), with dict-style rows."""

    def __init__(self, conn):
        self._conn = conn

    def execute(self, sql, params=()):
        cur = self._conn.cursor(row_factory=dict_row)
        cur.execute(sql.replace("?", "%s"), params)
        return cur

    def commit(self):
        self._conn.commit()

    def close(self):
        self._conn.close()


def get_db():
    """Return a connection for this request, creating it if needed."""
    if "db" not in g:
        url = _database_url()
        if url and _HAVE_PSYCOPG:
            # One connection per request; the pooled Neon URL is the
            # right one for this pattern (see README).
            g.db = _PgConnection(psycopg.connect(url))
        else:
            g.db = sqlite3.connect(current_app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    """Create the tables if they do not exist yet."""
    url = _database_url()
    if url and _HAVE_PSYCOPG:
        conn = psycopg.connect(url)
        try:
            with conn.cursor() as cur:
                cur.execute(SCHEMA_PG)
            conn.commit()
        finally:
            conn.close()
        return
    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)
    db = sqlite3.connect(app.config["DATABASE"])
    try:
        db.executescript(SCHEMA)
        db.commit()
    finally:
        db.close()
