import sqlite3
from pathlib import Path

from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.stored_frame import StoredFrame

_VIDEOS = """
CREATE TABLE IF NOT EXISTS videos (
    id INTEGER PRIMARY KEY, path TEXT NOT NULL UNIQUE, file_size INTEGER NOT NULL,
    mtime_ns INTEGER NOT NULL, fps REAL NOT NULL, duration REAL NOT NULL,
    sample_fps REAL NOT NULL, video_group TEXT, width INTEGER, height INTEGER
)
"""
_FRAMES = """
CREATE TABLE IF NOT EXISTS frames (
    id INTEGER PRIMARY KEY, video_id INTEGER NOT NULL,
    time REAL NOT NULL, fingerprint TEXT NOT NULL, embedding BLOB,
    FOREIGN KEY(video_id) REFERENCES videos(id) ON DELETE CASCADE
)
"""
_VIDEO_COLUMNS = "id, path, file_size, mtime_ns, fps, duration, sample_fps, video_group, width, height"


class FingerprintStore:
    def __init__(self, *, path: str) -> None:
        self._path = Path(path).expanduser()
        self._connection: sqlite3.Connection | None = None

    def __enter__(self) -> "FingerprintStore":
        parent = self._path.parent
        parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self._path)
        connection.isolation_level = None
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute(_VIDEOS)
        connection.execute(_FRAMES)
        self._connection = connection
        self._ensure_column(table="videos", column="video_group", ddl="TEXT")
        self._ensure_column(table="videos", column="width", ddl="INTEGER")
        self._ensure_column(table="videos", column="height", ddl="INTEGER")
        self._ensure_column(table="frames", column="embedding", ddl="BLOB")
        connection.execute("CREATE INDEX IF NOT EXISTS frames_by_video ON frames(video_id)")
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        connection = self._connection
        self._connection = None
        if connection is None:
            return
        connection.close()

    def connection(self) -> sqlite3.Connection:
        connection = self._connection
        if connection is None:
            raise RuntimeError("fingerprint store is not open")
        return connection

    def _ensure_column(self, *, table: str, column: str, ddl: str) -> None:
        connection = self.connection()
        rows = connection.execute(f"PRAGMA table_info({table})").fetchall()
        found = False
        for row in rows:
            if row[1] == column:
                found = True
        if found is True:
            return
        connection.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")

    def find_video(self, *, path: str) -> CachedVideo | None:
        connection = self.connection()
        row = connection.execute(
            f"SELECT {_VIDEO_COLUMNS} FROM videos WHERE path = ?",
            (path,),
        ).fetchone()
        if row is None:
            return None
        return self._video(row=row)

    def list_videos(self) -> tuple[CachedVideo, ...]:
        connection = self.connection()
        rows = connection.execute(
            f"SELECT {_VIDEO_COLUMNS} FROM videos ORDER BY id",
        ).fetchall()
        videos: list[CachedVideo] = []
        for row in rows:
            videos.append(self._video(row=row))
        return tuple(videos)

    def update_group(self, *, path: str, group: str | None) -> None:
        connection = self.connection()
        connection.execute(
            "UPDATE videos SET video_group = ? WHERE path = ?",
            (group, path),
        )

    def update_dimensions(self, *, path: str, width: int, height: int) -> None:
        connection = self.connection()
        connection.execute(
            "UPDATE videos SET width = ?, height = ? WHERE path = ?",
            (width, height, path),
        )

    def _video(self, *, row) -> CachedVideo:
        return CachedVideo(
            id=row[0], path=row[1], file_size=row[2], mtime_ns=row[3],
            fps=row[4], duration=row[5], sample_fps=row[6], group=row[7],
            width=row[8], height=row[9],
        )

    def list_frames(self) -> tuple[StoredFrame, ...]:
        connection = self.connection()
        rows = connection.execute(
            "SELECT video_id, time, fingerprint FROM frames ORDER BY video_id, time, id",
        ).fetchall()
        frames: list[StoredFrame] = []
        for row in rows:
            frames.append(StoredFrame(video_id=row[0], time=row[1], fingerprint=row[2]))
        return tuple(frames)

    def list_frames_for(self, *, video_id: int) -> tuple[StoredFrame, ...]:
        connection = self.connection()
        rows = connection.execute(
            "SELECT video_id, time, fingerprint FROM frames WHERE video_id = ? ORDER BY time, id",
            (video_id,),
        ).fetchall()
        frames: list[StoredFrame] = []
        for row in rows:
            frames.append(StoredFrame(video_id=row[0], time=row[1], fingerprint=row[2]))
        return tuple(frames)

    def frame_count_for(self, *, paths: tuple[str, ...]) -> int:
        if len(paths) == 0:
            return 0
        placeholders = ",".join("?" for _ in paths)
        query = (
            "SELECT COUNT(*) FROM frames JOIN videos ON videos.id = frames.video_id "
            f"WHERE videos.path IN ({placeholders})"
        )
        connection = self.connection()
        row = connection.execute(query, paths).fetchone()
        if row is None:
            return 0
        return int(row[0])

    def resolved_path(self) -> str:
        return str(self._path)
