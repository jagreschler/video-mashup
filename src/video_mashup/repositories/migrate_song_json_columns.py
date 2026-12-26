import json
import sqlite3

from video_mashup.queries.build_song_segments import BuildSongSegments
from video_mashup.value_objects.song_segment import SongSegment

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


class MigrateSongJsonColumns:
    def call(self, *, connection: sqlite3.Connection, names: list[str]) -> None:
        connection.execute(_TEMPLATES)
        connection.execute(_CUTS)
        rows = self._songs(connection=connection, names=names)
        for row in rows:
            self._maybe_copy(connection=connection, row=row, names=names)
        if "cuts_json" in names:
            connection.execute("ALTER TABLE songs DROP COLUMN cuts_json")
        if "speaking_json" in names:
            connection.execute("ALTER TABLE songs DROP COLUMN speaking_json")

    def _songs(self, *, connection: sqlite3.Connection, names: list[str]):
        columns = ["id", "name", "source_path", "duration_seconds", "created_at"]
        if "cuts_json" in names:
            columns.append("cuts_json")
        if "speaking_json" in names:
            columns.append("speaking_json")
        selected = ", ".join(columns)
        query = f"SELECT {selected} FROM songs"
        return connection.execute(query).fetchall()

    def _maybe_copy(self, *, connection: sqlite3.Connection, row, names: list[str]) -> None:
        song_id = row[0]
        counted = connection.execute(
            "SELECT COUNT(*) FROM song_templates WHERE song_id = ?", (song_id,),
        ).fetchone()
        if int(counted[0]) > 0:
            return
        cuts = self._cuts(row=row, names=names)
        speaking = self._speaking(row=row, names=names)
        if len(cuts) == 0 and len(speaking) == 0:
            return
        duration = row[3]
        builder = BuildSongSegments()
        segments = builder.call(cuts=cuts, duration_seconds=duration, speaking_ranges=speaking)
        self._insert(connection=connection, row=row, segments=segments)
        connection.execute("UPDATE songs SET song_template_count = 1 WHERE id = ?", (song_id,))

    def _cuts(self, *, row, names: list[str]) -> tuple[float, ...]:
        if "cuts_json" not in names:
            return ()
        index = 5
        payload = row[index]
        if payload is None or payload == "" or payload == "[]":
            return ()
        raw = json.loads(payload)
        cuts = []
        for value in raw:
            cuts.append(float(value))
        return tuple(cuts)

    def _speaking(self, *, row, names: list[str]) -> tuple[tuple[float, float], ...]:
        if "speaking_json" not in names:
            return ()
        index = 5
        if "cuts_json" in names:
            index = 6
        payload = row[index]
        if payload is None or payload == "" or payload == "[]":
            return ()
        raw = json.loads(payload)
        ranges = []
        for pair in raw:
            ranges.append((float(pair[0]), float(pair[1])))
        return tuple(ranges)

    def _insert(self, *, connection: sqlite3.Connection, row, segments: tuple[SongSegment, ...]) -> None:
        song_id = row[0]
        name = row[1]
        source_path = row[2]
        duration = row[3]
        created_at = row[4]
        connection.execute(
            "INSERT INTO song_templates (song_id, name, source_path, duration_seconds, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (song_id, name, source_path, duration, created_at),
        )
        found = connection.execute("SELECT id FROM song_templates WHERE name = ?", (name,)).fetchone()
        template_id = found[0]
        position = 0
        for segment in segments:
            quiet = 0
            if segment.speaking is True:
                quiet = 1
            start = round(segment.start_seconds, 3)
            end = round(segment.end_seconds, 3)
            connection.execute(
                "INSERT INTO song_cuts (song_template_id, position, start_seconds, end_seconds, quiet) "
                "VALUES (?, ?, ?, ?, ?)",
                (template_id, position, start, end, quiet),
            )
            position = position + 1
