"""SQLite helpers for the PvP Team Generator web app.

Plain sqlite3 + stdlib only. No ORM, so the schema is easy to read
in a portfolio review.

Tables:
  users        - one row per account. Passwords are hashed, never stored.
  saved_teams  - one row per saved team, always tied to a user_id.
  box_pokemon  - one row per Pokemon in a user's box, tied to a user_id.

Every query that reads a user's teams or box filters on user_id,
so one user can never see another user's data.
"""
import sqlite3

from flask import current_app, g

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


def get_db():
    """Return a connection for this request, creating it if needed."""
    if "db" not in g:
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
    import os

    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)
    db = sqlite3.connect(app.config["DATABASE"])
    try:
        db.executescript(SCHEMA)
        db.commit()
    finally:
        db.close()
