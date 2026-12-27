import sqlite3
from pathlib import Path

from video_mashup.repositories.ensure_song_columns import EnsureSongColumns
from video_mashup.value_objects.song_cuts import SongCuts

_SONGS = """
CREATE TABLE IF NOT EXISTS songs (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, source_path TEXT NOT NULL,
    audio_path TEXT, duration_seconds REAL NOT NULL, created_at TEXT NOT NULL,
    artist TEXT NOT NULL DEFAULT '', song_template_count INTEGER NOT NULL DEFAULT 0
)
"""
_SELECT = "SELECT name, source_path, audio_path, duration_seconds, created_at, artist, song_template_count "


class SongLibrary:
    def __init__(self, *, path: str) -> None:
        self._path = Path(path).expanduser()

    def save(self, *, song: SongCuts) -> None:
        parent = self._path.parent
        parent.mkdir(parents=True, exist_ok=True)
        connection = self._connect()
        try:
            connection.execute(
                "INSERT INTO songs (name, source_path, audio_path, duration_seconds, created_at, artist) "
                "VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(name) DO UPDATE SET source_path = excluded.source_path, "
                "audio_path = excluded.audio_path, duration_seconds = excluded.duration_seconds, "
                "created_at = excluded.created_at, artist = excluded.artist",
                (song.name, song.source_path, song.audio_path, song.duration_seconds, song.created_at, song.artist),
            )
            connection.commit()
        finally:
            connection.close()

    def find(self, *, name: str) -> SongCuts | None:
        row = self._song_row(query=_SELECT + "FROM songs WHERE name = ?", value=name)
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
                insert = "INSERT INTO songs (name, source_path, audio_path, duration_seconds, created_at, artist) VALUES (?, '', ?, ?, ?, ?)"
                cursor = connection.execute(insert, (name, audio_path, duration_seconds, created_at, artist))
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
            update = "UPDATE songs SET artist = ?, duration_seconds = ?, audio_path = ? WHERE id = ?"
            connection.execute(update, (next_artist, next_duration, next_audio, song_id))
            connection.commit()
            return (song_id, False)
        finally:
            connection.close()

    def set_template_count(self, *, song_id: int, count: int) -> None:
        self._execute_write(query="UPDATE songs SET song_template_count = ? WHERE id = ?", params=(count, song_id))

    def set_audio_path(self, *, song_id: int, audio_path: str) -> None:
        self._execute_write(query="UPDATE songs SET audio_path = ? WHERE id = ?", params=(audio_path, song_id))

    def find_id(self, *, name: str) -> int | None:
        row = self._song_row(query="SELECT id FROM songs WHERE name = ?", value=name)
        if row is None:
            return None
        return row[0]

    def find_by_id(self, *, song_id: int) -> SongCuts | None:
        row = self._song_row(query=_SELECT + "FROM songs WHERE id = ?", value=song_id)
        if row is None:
            return None
        return self._song(row=row)

    def delete_by_id(self, *, song_id: int) -> None:
        self._execute_write(query="DELETE FROM songs WHERE id = ?", params=(song_id,))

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

    def _execute_write(self, *, query: str, params: tuple) -> None:
        if self._path.is_file() is False:
            return
        connection = self._connect()
        try:
            connection.execute(query, params)
            connection.commit()
        finally:
            connection.close()

    def _song_row(self, *, query: str, value):
        if self._path.is_file() is False:
            return None
        connection = self._connect()
        try:
            row = connection.execute(query, (value,)).fetchone()
        finally:
            connection.close()
        return row

    def _song(self, *, row) -> SongCuts:
        song = SongCuts(
            name=row[0], source_path=row[1], audio_path=row[2], duration_seconds=row[3],
            cuts=(), created_at=row[4], speaking_ranges=(), artist=row[5], song_template_count=row[6],
        )
        return song

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path)
        connection.execute(_SONGS)
        ensurer = EnsureSongColumns()
        ensurer.call(connection=connection)
        connection.commit()
        return connection
