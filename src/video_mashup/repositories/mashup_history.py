import json
import sqlite3
from pathlib import Path

from video_mashup.repositories.pair_use_counts import PairUseCounts
from video_mashup.value_objects.saved_mashup import SavedMashup

_MASHUPS = """
CREATE TABLE IF NOT EXISTS mashups (
    id INTEGER PRIMARY KEY AUTOINCREMENT, combo_key TEXT NOT NULL, video_paths TEXT NOT NULL,
    project_path TEXT NOT NULL, xml_path TEXT, created_at TEXT NOT NULL
)
"""


class MashupHistory:
    def __init__(self, *, path: str) -> None:
        self._path = Path(path).expanduser()

    def combo_key(self, *, paths: tuple[str, ...]) -> str:
        unique = sorted(set(paths))
        return json.dumps(unique)

    def record(self, *, combo_key: str, video_paths: str, project_path: str, created_at: str, pairs) -> None:
        connection = self._connect()
        try:
            connection.execute(
                "INSERT INTO mashups (combo_key, video_paths, project_path, xml_path, created_at) "
                "VALUES (?, ?, ?, NULL, ?)",
                (combo_key, video_paths, project_path, created_at),
            )
            counts = PairUseCounts(path=str(self._path))
            counts.add(connection=connection, pairs=pairs)
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def update_xml(self, *, project_path: str, xml_path: str) -> None:
        if self._path.is_file() is False:
            return
        connection = self._connect()
        try:
            connection.execute(
                "UPDATE mashups SET xml_path = ? WHERE project_path = ?",
                (xml_path, project_path),
            )
            connection.commit()
        finally:
            connection.close()

    def list_all(self) -> tuple[SavedMashup, ...]:
        if self._path.is_file() is False:
            return ()
        connection = self._connect()
        try:
            rows = connection.execute(
                "SELECT id, combo_key, video_paths, project_path, xml_path, created_at FROM mashups ORDER BY id",
            ).fetchall()
        finally:
            connection.close()
        saved = []
        for row in rows:
            saved.append(
                SavedMashup(
                    id=row[0], combo_key=row[1], video_paths=row[2], project_path=row[3],
                    xml_path=row[4], created_at=row[5],
                )
            )
        return tuple(saved)

    def delete(self, *, mashup_id: int) -> None:
        if self._path.is_file() is False:
            return
        connection = self._connect()
        try:
            connection.execute("DELETE FROM mashups WHERE id = ?", (mashup_id,))
            connection.commit()
        finally:
            connection.close()

    def clear_xml(self, *, mashup_id: int) -> None:
        if self._path.is_file() is False:
            return
        connection = self._connect()
        try:
            connection.execute("UPDATE mashups SET xml_path = NULL WHERE id = ?", (mashup_id,))
            connection.commit()
        finally:
            connection.close()

    def used_combos(self) -> tuple[str, ...]:
        if self._path.is_file() is False:
            return ()
        connection = self._connect()
        try:
            rows = connection.execute("SELECT combo_key FROM mashups ORDER BY id").fetchall()
        finally:
            connection.close()
        keys = []
        for row in rows:
            keys.append(row[0])
        return tuple(keys)

    def find_pair(self, *, path_a: str, path_b: str) -> SavedMashup | None:
        if self._path.is_file() is False:
            return None
        connection = self._connect()
        try:
            rows = connection.execute(
                "SELECT id, combo_key, video_paths, project_path, xml_path, created_at FROM mashups ORDER BY id",
            ).fetchall()
        finally:
            connection.close()
        found = None
        for row in rows:
            paths = json.loads(row[2])
            if path_a in paths and path_b in paths:
                found = SavedMashup(
                    id=row[0], combo_key=row[1], video_paths=row[2], project_path=row[3],
                    xml_path=row[4], created_at=row[5],
                )
        return found

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path)
        connection.execute(_MASHUPS)
        return connection
