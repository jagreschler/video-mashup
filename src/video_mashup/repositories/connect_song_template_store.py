import sqlite3
from pathlib import Path

_SONGS = """
CREATE TABLE IF NOT EXISTS songs (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, source_path TEXT NOT NULL,
    audio_path TEXT, duration_seconds REAL NOT NULL, created_at TEXT NOT NULL,
    artist TEXT NOT NULL DEFAULT '', song_template_count INTEGER NOT NULL DEFAULT 0
)
"""
_TEMPLATES = """
CREATE TABLE IF NOT EXISTS song_templates (
    id INTEGER PRIMARY KEY, song_id INTEGER NOT NULL REFERENCES songs(id) ON DELETE CASCADE,
    name TEXT NOT NULL UNIQUE, source_path TEXT NOT NULL, duration_seconds REAL NOT NULL, created_at TEXT NOT NULL
)
"""
_CUTS = """
CREATE TABLE IF NOT EXISTS song_cuts (
    id INTEGER PRIMARY KEY, song_template_id INTEGER NOT NULL REFERENCES song_templates(id) ON DELETE CASCADE,
    position INTEGER NOT NULL, start_seconds REAL NOT NULL, end_seconds REAL NOT NULL,
    quiet INTEGER NOT NULL DEFAULT 0
)
"""


class ConnectSongTemplateStore:
    def call(self, *, path: Path) -> sqlite3.Connection:
        connection = sqlite3.connect(path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute(_SONGS)
        connection.execute(_TEMPLATES)
        connection.execute(_CUTS)
        return connection
