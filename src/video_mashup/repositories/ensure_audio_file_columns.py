import sqlite3


class EnsureAudioFileColumns:
    def call(self, *, connection: sqlite3.Connection) -> None:
        names = self._names(connection=connection)
        if "song_id" not in names:
            connection.execute("ALTER TABLE audio_files ADD COLUMN song_id INTEGER REFERENCES songs(id)")
        if "file_size" not in names:
            connection.execute("ALTER TABLE audio_files ADD COLUMN file_size INTEGER")
        if "mtime_ns" not in names:
            connection.execute("ALTER TABLE audio_files ADD COLUMN mtime_ns INTEGER")

    def _names(self, *, connection: sqlite3.Connection) -> list[str]:
        rows = connection.execute("PRAGMA table_info(audio_files)").fetchall()
        names = []
        for row in rows:
            names.append(row[1])
        return names
