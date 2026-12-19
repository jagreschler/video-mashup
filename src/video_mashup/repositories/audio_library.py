import sqlite3
from pathlib import Path

from video_mashup.value_objects.audio_file import AudioFile

_AUDIO_FILES = """
CREATE TABLE IF NOT EXISTS audio_files (
    path TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL
)
"""


class AudioLibrary:
    def __init__(self, *, path: str) -> None:
        self._path = Path(path).expanduser()

    def save(self, *, audio: AudioFile) -> None:
        parent = self._path.parent
        parent.mkdir(parents=True, exist_ok=True)
        connection = self._connect()
        try:
            connection.execute(
                "INSERT INTO audio_files (path, name, created_at) VALUES (?, ?, ?) "
                "ON CONFLICT(path) DO UPDATE SET name = excluded.name, created_at = excluded.created_at",
                (audio.path, audio.name, audio.created_at),
            )
            connection.commit()
        finally:
            connection.close()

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

    def list_all(self) -> tuple[AudioFile, ...]:
        if self._path.is_file() is False:
            return ()
        connection = self._connect()
        try:
            rows = connection.execute(
                "SELECT path, name, created_at FROM audio_files ORDER BY name",
            ).fetchall()
        finally:
            connection.close()
        files = []
        for row in rows:
            files.append(AudioFile(path=row[0], name=row[1], created_at=row[2]))
        return tuple(files)

    def _hidden(self, *, stored: Path) -> bool:
        for part in stored.parts:
            if part.startswith(".") is True:
                return True
        return False

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path)
        connection.execute(_AUDIO_FILES)
        return connection
