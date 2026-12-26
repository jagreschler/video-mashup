import sqlite3
from pathlib import Path

from video_mashup.repositories.ensure_audio_file_columns import EnsureAudioFileColumns
from video_mashup.value_objects.audio_file import AudioFile

_SONGS = """
CREATE TABLE IF NOT EXISTS songs (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, source_path TEXT NOT NULL,
    audio_path TEXT, duration_seconds REAL NOT NULL, created_at TEXT NOT NULL,
    artist TEXT NOT NULL DEFAULT '', song_template_count INTEGER NOT NULL DEFAULT 0
)
"""
_AUDIO_FILES = """
CREATE TABLE IF NOT EXISTS audio_files (
    path TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL,
    song_id INTEGER REFERENCES songs(id), file_size INTEGER, mtime_ns INTEGER
)
"""
_SELECT = "SELECT path, name, created_at, song_id, file_size, mtime_ns FROM audio_files"


class AudioLibrary:
    def __init__(self, *, path: str) -> None:
        self._path = Path(path).expanduser()

    def save(self, *, audio: AudioFile) -> None:
        parent = self._path.parent
        parent.mkdir(parents=True, exist_ok=True)
        connection = self._connect()
        try:
            connection.execute(
                "INSERT INTO audio_files (path, name, created_at, song_id, file_size, mtime_ns) "
                "VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(path) DO UPDATE SET name = excluded.name, created_at = excluded.created_at, "
                "song_id = COALESCE(excluded.song_id, audio_files.song_id), "
                "file_size = excluded.file_size, mtime_ns = excluded.mtime_ns",
                (audio.path, audio.name, audio.created_at, audio.song_id, audio.file_size, audio.mtime_ns),
            )
            connection.commit()
        finally:
            connection.close()

    def save_stats(self, *, updates: tuple[tuple[str, int, int], ...]) -> None:
        if len(updates) == 0:
            return
        if self._path.is_file() is False:
            return
        connection = self._connect()
        try:
            for path, file_size, mtime_ns in updates:
                connection.execute(
                    "UPDATE audio_files SET file_size = ?, mtime_ns = ? WHERE path = ?",
                    (file_size, mtime_ns, path),
                )
            connection.commit()
        finally:
            connection.close()

    def link_song(self, *, path: str, song_id: int | None) -> None:
        if self._path.is_file() is False:
            return
        connection = self._connect()
        try:
            connection.execute("UPDATE audio_files SET song_id = ? WHERE path = ?", (song_id, path))
            connection.commit()
        finally:
            connection.close()

    def list_for_song(self, *, song_id: int) -> tuple[AudioFile, ...]:
        if self._path.is_file() is False:
            return ()
        connection = self._connect()
        try:
            rows = connection.execute(_SELECT + " WHERE song_id = ? ORDER BY name", (song_id,)).fetchall()
        finally:
            connection.close()
        files = self._files(rows=rows)
        return files

    def delete_hidden(self) -> None:
        if self._path.is_file() is False:
            return
        connection = self._connect()
        try:
            rows = connection.execute("SELECT path FROM audio_files").fetchall()
            for row in rows:
                stored = Path(row[0])
                if self._hidden(stored=stored) is True:
                    connection.execute("DELETE FROM audio_files WHERE path = ?", (row[0],))
            connection.commit()
        finally:
            connection.close()

    def count_linked_songs(self) -> int:
        if self._path.is_file() is False:
            return 0
        connection = self._connect()
        try:
            row = connection.execute("SELECT COUNT(DISTINCT song_id) FROM audio_files WHERE song_id IS NOT NULL").fetchone()
        finally:
            connection.close()
        counted = int(row[0])
        return counted

    def find_by_path(self, *, path: str) -> AudioFile | None:
        if self._path.is_file() is False:
            return None
        connection = self._connect()
        try:
            row = connection.execute(_SELECT + " WHERE path = ?", (path,)).fetchone()
        finally:
            connection.close()
        if row is None:
            return None
        files = self._files(rows=(row,))
        return files[0]

    def list_all(self) -> tuple[AudioFile, ...]:
        if self._path.is_file() is False:
            return ()
        connection = self._connect()
        try:
            rows = connection.execute(_SELECT + " ORDER BY name").fetchall()
        finally:
            connection.close()
        files = self._files(rows=rows)
        return files

    def _files(self, *, rows) -> tuple[AudioFile, ...]:
        files = []
        for row in rows:
            files.append(AudioFile(path=row[0], name=row[1], created_at=row[2], song_id=row[3], file_size=row[4], mtime_ns=row[5]))
        return tuple(files)

    def _hidden(self, *, stored: Path) -> bool:
        for part in stored.parts:
            if part.startswith(".") is True:
                return True
        return False

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path)
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute(_SONGS)
        connection.execute(_AUDIO_FILES)
        ensurer = EnsureAudioFileColumns()
        ensurer.call(connection=connection)
        return connection
