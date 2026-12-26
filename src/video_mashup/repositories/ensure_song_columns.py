import sqlite3

from video_mashup.repositories.migrate_song_json_columns import MigrateSongJsonColumns


class EnsureSongColumns:
    def call(self, *, connection: sqlite3.Connection) -> None:
        names = self._names(connection=connection)
        if "artist" not in names:
            connection.execute("ALTER TABLE songs ADD COLUMN artist TEXT NOT NULL DEFAULT ''")
        if "song_template_count" not in names:
            connection.execute(
                "ALTER TABLE songs ADD COLUMN song_template_count INTEGER NOT NULL DEFAULT 0",
            )
            self._backfill(connection=connection)
        names = self._names(connection=connection)
        has_cuts = "cuts_json" in names
        has_speaking = "speaking_json" in names
        if has_cuts is False and has_speaking is False:
            return
        migrator = MigrateSongJsonColumns()
        migrator.call(connection=connection, names=names)

    def _names(self, *, connection: sqlite3.Connection) -> list[str]:
        rows = connection.execute("PRAGMA table_info(songs)").fetchall()
        names = []
        for row in rows:
            names.append(row[1])
        return names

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
