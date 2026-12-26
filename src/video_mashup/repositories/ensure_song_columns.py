import sqlite3


class EnsureSongColumns:
    def call(self, *, connection: sqlite3.Connection) -> None:
        rows = connection.execute("PRAGMA table_info(songs)").fetchall()
        names = []
        for row in rows:
            names.append(row[1])
        if "speaking_json" not in names:
            connection.execute("ALTER TABLE songs ADD COLUMN speaking_json TEXT NOT NULL DEFAULT '[]'")
        if "artist" not in names:
            connection.execute("ALTER TABLE songs ADD COLUMN artist TEXT NOT NULL DEFAULT ''")
        if "song_template_count" not in names:
            connection.execute(
                "ALTER TABLE songs ADD COLUMN song_template_count INTEGER NOT NULL DEFAULT 0",
            )
            self._backfill(connection=connection)

    def _backfill(self, *, connection: sqlite3.Connection) -> None:
        row = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'song_templates'",
        ).fetchone()
        if row is None:
            return
        connection.execute(
            "UPDATE songs SET song_template_count = ("
            "SELECT COUNT(*) FROM song_templates WHERE song_templates.song_id = songs.id)",
        )
