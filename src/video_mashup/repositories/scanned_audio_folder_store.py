import sqlite3
from pathlib import Path

from video_mashup.value_objects.scanned_audio_folder import ScannedAudioFolder

_TABLE = """
CREATE TABLE IF NOT EXISTS scanned_audio_folders (
    folder_path TEXT PRIMARY KEY,
    entry_count INTEGER NOT NULL,
    scanned_at TEXT NOT NULL
)
"""


class ScannedAudioFolderStore:
    def __init__(self, *, path: str) -> None:
        self._path = Path(path).expanduser()

    def save(self, *, folder_path: str, entry_count: int, scanned_at: str) -> None:
        parent = self._path.parent
        parent.mkdir(parents=True, exist_ok=True)
        connection = self._connect()
        try:
            connection.execute(
                "INSERT INTO scanned_audio_folders (folder_path, entry_count, scanned_at) "
                "VALUES (?, ?, ?) ON CONFLICT(folder_path) DO UPDATE SET "
                "entry_count = excluded.entry_count, scanned_at = excluded.scanned_at",
                (folder_path, entry_count, scanned_at),
            )
            connection.commit()
        finally:
            connection.close()

    def list_all(self) -> tuple[ScannedAudioFolder, ...]:
        if self._path.is_file() is False:
            return ()
        connection = self._connect()
        try:
            rows = connection.execute(
                "SELECT folder_path, entry_count FROM scanned_audio_folders ORDER BY folder_path",
            ).fetchall()
        finally:
            connection.close()
        folders = []
        for row in rows:
            folders.append(ScannedAudioFolder(folder_path=row[0], entry_count=int(row[1])))
        return tuple(folders)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path)
        connection.execute(_TABLE)
        return connection
