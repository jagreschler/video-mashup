import sqlite3
from pathlib import Path

from video_mashup.repositories.connect_song_template_store import ConnectSongTemplateStore
from video_mashup.repositories.song_template_cuts import SongTemplateCuts
from video_mashup.value_objects.saved_song_template import SavedSongTemplate
from video_mashup.value_objects.song_segment import SongSegment

_SELECT = "SELECT id, song_id, name, source_path, duration_seconds, created_at "


class SongTemplateStore:
    def __init__(self, *, path: str) -> None:
        self._path = Path(path).expanduser()

    def save(self, *, song_id: int, name: str, source_path: str, duration_seconds: float, created_at: str, cuts: tuple[SongSegment, ...]) -> int:
        parent = self._path.parent
        parent.mkdir(parents=True, exist_ok=True)
        connection = self._connect()
        try:
            connection.execute(
                "INSERT INTO song_templates (song_id, name, source_path, duration_seconds, created_at) "
                "VALUES (?, ?, ?, ?, ?) ON CONFLICT(name) DO UPDATE SET song_id = excluded.song_id, "
                "source_path = excluded.source_path, duration_seconds = excluded.duration_seconds, "
                "created_at = excluded.created_at",
                (song_id, name, source_path, duration_seconds, created_at),
            )
            row = connection.execute("SELECT id FROM song_templates WHERE name = ?", (name,)).fetchone()
            template_id = row[0]
            connection.execute("DELETE FROM song_cuts WHERE song_template_id = ?", (template_id,))
            writer = SongTemplateCuts()
            writer.insert(connection=connection, template_id=template_id, cuts=cuts)
            connection.commit()
        finally:
            connection.close()
        return template_id

    def find(self, *, name: str) -> SavedSongTemplate | None:
        if self._path.is_file() is False:
            return None
        connection = self._connect()
        try:
            row = connection.execute(_SELECT + "FROM song_templates WHERE name = ?", (name,)).fetchone()
            if row is None:
                return None
            reader = SongTemplateCuts()
            cuts = reader.read(connection=connection, template_id=row[0])
        finally:
            connection.close()
        return self._template(row=row, cuts=cuts)

    def count_for_song(self, *, song_id: int) -> int:
        if self._path.is_file() is False:
            return 0
        connection = self._connect()
        try:
            row = connection.execute("SELECT COUNT(*) FROM song_templates WHERE song_id = ?", (song_id,)).fetchone()
        finally:
            connection.close()
        counted = int(row[0])
        return counted

    def delete(self, *, name: str) -> int | None:
        if self._path.is_file() is False:
            return None
        connection = self._connect()
        try:
            row = connection.execute("SELECT song_id FROM song_templates WHERE name = ?", (name,)).fetchone()
            if row is None:
                return None
            song_id = row[0]
            connection.execute("DELETE FROM song_templates WHERE name = ?", (name,))
            connection.commit()
        finally:
            connection.close()
        return song_id

    def delete_for_song(self, *, song_id: int) -> int:
        if self._path.is_file() is False:
            return 0
        connection = self._connect()
        try:
            row = connection.execute("SELECT COUNT(*) FROM song_templates WHERE song_id = ?", (song_id,)).fetchone()
            deleted = int(row[0])
            connection.execute("DELETE FROM song_templates WHERE song_id = ?", (song_id,))
            connection.commit()
        finally:
            connection.close()
        return deleted

    def reassign_song(self, *, name: str, song_id: int) -> None:
        if self._path.is_file() is False:
            return
        connection = self._connect()
        try:
            connection.execute("UPDATE song_templates SET song_id = ? WHERE name = ?", (song_id, name))
            connection.commit()
        finally:
            connection.close()

    def rename(self, *, old_name: str, new_name: str) -> bool:
        if self._path.is_file() is False:
            return False
        connection = self._connect()
        try:
            cursor = connection.execute(
                "UPDATE song_templates SET name = ? WHERE name = ?", (new_name, old_name),
            )
            connection.commit()
            changed = cursor.rowcount > 0
        finally:
            connection.close()
        return changed

    def list_for_song(self, *, song_id: int) -> tuple[SavedSongTemplate, ...]:
        query = _SELECT + "FROM song_templates WHERE song_id = ? ORDER BY name"
        listed = self._listed(query=query, parameters=(song_id,))
        return listed

    def list_all(self) -> tuple[SavedSongTemplate, ...]:
        query = _SELECT + "FROM song_templates ORDER BY name"
        listed = self._listed(query=query, parameters=())
        return listed

    def _listed(self, *, query: str, parameters: tuple) -> tuple[SavedSongTemplate, ...]:
        if self._path.is_file() is False:
            return ()
        connection = self._connect()
        try:
            rows = connection.execute(query, parameters).fetchall()
            templates = []
            for row in rows:
                reader = SongTemplateCuts()
                cuts = reader.read(connection=connection, template_id=row[0])
                templates.append(self._template(row=row, cuts=cuts))
        finally:
            connection.close()
        return tuple(templates)

    def _template(self, *, row, cuts: tuple[SongSegment, ...]) -> SavedSongTemplate:
        return SavedSongTemplate(
            id=row[0], song_id=row[1], name=row[2], source_path=row[3], duration_seconds=row[4],
            created_at=row[5], cuts=cuts,
        )

    def _connect(self) -> sqlite3.Connection:
        connector = ConnectSongTemplateStore()
        return connector.call(path=self._path)
