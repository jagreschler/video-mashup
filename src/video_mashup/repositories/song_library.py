import json
import sqlite3
from pathlib import Path

from video_mashup.value_objects.song_cuts import SongCuts

_SONGS = """
CREATE TABLE IF NOT EXISTS songs (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, source_path TEXT NOT NULL,
    audio_path TEXT, duration_seconds REAL NOT NULL, cuts_json TEXT NOT NULL, created_at TEXT NOT NULL,
    speaking_json TEXT NOT NULL DEFAULT '[]'
)
"""
_SELECT = (
    "SELECT name, source_path, audio_path, duration_seconds, cuts_json, created_at, speaking_json "
)


class SongLibrary:
    def __init__(self, *, path: str) -> None:
        self._path = Path(path).expanduser()

    def save(self, *, song: SongCuts) -> None:
        parent = self._path.parent
        parent.mkdir(parents=True, exist_ok=True)
        connection = self._connect()
        cuts_json = json.dumps(list(song.cuts))
        speaking_json = self._speaking_json(ranges=song.speaking_ranges)
        try:
            connection.execute(
                "INSERT INTO songs (name, source_path, audio_path, duration_seconds, cuts_json, "
                "created_at, speaking_json) VALUES (?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(name) DO UPDATE SET source_path = excluded.source_path, "
                "audio_path = excluded.audio_path, duration_seconds = excluded.duration_seconds, "
                "cuts_json = excluded.cuts_json, created_at = excluded.created_at, "
                "speaking_json = excluded.speaking_json",
                (
                    song.name, song.source_path, song.audio_path, song.duration_seconds,
                    cuts_json, song.created_at, speaking_json,
                ),
            )
            connection.commit()
        finally:
            connection.close()

    def find(self, *, name: str) -> SongCuts | None:
        if self._path.is_file() is False:
            return None
        connection = self._connect()
        try:
            row = connection.execute(
                _SELECT + "FROM songs WHERE name = ?",
                (name,),
            ).fetchone()
        finally:
            connection.close()
        if row is None:
            return None
        return self._song(row=row)

    def list_all(self) -> tuple[SongCuts, ...]:
        if self._path.is_file() is False:
            return ()
        connection = self._connect()
        try:
            rows = connection.execute(_SELECT + "FROM songs ORDER BY name").fetchall()
        finally:
            connection.close()
        songs = []
        for row in rows:
            songs.append(self._song(row=row))
        return tuple(songs)

    def _song(self, *, row) -> SongCuts:
        cuts = json.loads(row[4])
        speaking = self._speaking_ranges(payload=row[6])
        return SongCuts(
            name=row[0], source_path=row[1], audio_path=row[2], duration_seconds=row[3],
            cuts=tuple(cuts), created_at=row[5], speaking_ranges=speaking,
        )

    def _speaking_json(self, *, ranges: tuple[tuple[float, float], ...]) -> str:
        pairs = []
        for start, end in ranges:
            pairs.append([start, end])
        return json.dumps(pairs)

    def _speaking_ranges(self, *, payload: str) -> tuple[tuple[float, float], ...]:
        raw = json.loads(payload)
        ranges = []
        for pair in raw:
            ranges.append((pair[0], pair[1]))
        return tuple(ranges)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path)
        connection.execute(_SONGS)
        self._ensure_speaking(connection=connection)
        return connection

    def _ensure_speaking(self, *, connection: sqlite3.Connection) -> None:
        rows = connection.execute("PRAGMA table_info(songs)").fetchall()
        found = False
        for row in rows:
            if row[1] == "speaking_json":
                found = True
        if found is True:
            return
        connection.execute("ALTER TABLE songs ADD COLUMN speaking_json TEXT NOT NULL DEFAULT '[]'")
