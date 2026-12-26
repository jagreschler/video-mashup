import json
import sqlite3
from pathlib import Path

from video_mashup.repositories.ensure_song_columns import EnsureSongColumns
from video_mashup.value_objects.song_cuts import SongCuts

_SONGS = """
CREATE TABLE IF NOT EXISTS songs (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, source_path TEXT NOT NULL,
    audio_path TEXT, duration_seconds REAL NOT NULL, cuts_json TEXT NOT NULL, created_at TEXT NOT NULL,
    speaking_json TEXT NOT NULL DEFAULT '[]', artist TEXT NOT NULL DEFAULT '',
    song_template_count INTEGER NOT NULL DEFAULT 0
)
"""
_SELECT = (
    "SELECT name, source_path, audio_path, duration_seconds, cuts_json, created_at, speaking_json, artist, song_template_count "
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
                "created_at, speaking_json, artist) VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(name) DO UPDATE SET source_path = excluded.source_path, "
                "audio_path = excluded.audio_path, duration_seconds = excluded.duration_seconds, "
                "cuts_json = excluded.cuts_json, created_at = excluded.created_at, "
                "speaking_json = excluded.speaking_json, artist = excluded.artist",
                (
                    song.name, song.source_path, song.audio_path, song.duration_seconds,
                    cuts_json, song.created_at, speaking_json, song.artist,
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
            row = connection.execute(_SELECT + "FROM songs WHERE name = ?", (name,)).fetchone()
        finally:
            connection.close()
        if row is None:
            return None
        return self._song(row=row)

    def ensure_song(self, *, name: str, artist: str, duration_seconds: float, audio_path: str, created_at: str) -> tuple[int, bool]:
        parent = self._path.parent
        parent.mkdir(parents=True, exist_ok=True)
        connection = self._connect()
        try:
            row = connection.execute("SELECT id, artist, duration_seconds, audio_path FROM songs WHERE name = ?", (name,)).fetchone()
            if row is None:
                cursor = connection.execute("INSERT INTO songs (name, source_path, audio_path, duration_seconds, cuts_json, created_at, speaking_json, artist) VALUES (?, '', ?, ?, '[]', ?, '[]', ?)", (name, audio_path, duration_seconds, created_at, artist))
                connection.commit()
                return (cursor.lastrowid, True)
            song_id = row[0]
            next_artist = row[1]
            if next_artist == "" and artist != "":
                next_artist = artist
            next_duration = row[2]
            if next_duration <= 0 and duration_seconds > 0:
                next_duration = duration_seconds
            next_audio = row[3]
            if next_audio is None or next_audio == "":
                next_audio = audio_path
            connection.execute("UPDATE songs SET artist = ?, duration_seconds = ?, audio_path = ? WHERE id = ?", (next_artist, next_duration, next_audio, song_id))
            connection.commit()
            return (song_id, False)
        finally:
            connection.close()

    def set_template_count(self, *, song_id: int, count: int) -> None:
        if self._path.is_file() is False:
            return
        connection = self._connect()
        try:
            connection.execute("UPDATE songs SET song_template_count = ? WHERE id = ?", (count, song_id))
            connection.commit()
        finally:
            connection.close()

    def find_id(self, *, name: str) -> int | None:
        if self._path.is_file() is False:
            return None
        connection = self._connect()
        try:
            row = connection.execute("SELECT id FROM songs WHERE name = ?", (name,)).fetchone()
        finally:
            connection.close()
        if row is None:
            return None
        return row[0]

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
            cuts=tuple(cuts), created_at=row[5], speaking_ranges=speaking, artist=row[7],
            song_template_count=row[8],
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
        ensurer = EnsureSongColumns()
        ensurer.call(connection=connection)
        connection.commit()
        return connection
