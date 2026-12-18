import sqlite3
from pathlib import Path

from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.stored_frame import StoredFrame

_VIDEOS = """
CREATE TABLE IF NOT EXISTS videos (
    id INTEGER PRIMARY KEY,
    path TEXT NOT NULL UNIQUE,
    file_size INTEGER NOT NULL,
    mtime_ns INTEGER NOT NULL,
    fps REAL NOT NULL,
    duration REAL NOT NULL,
    sample_fps REAL NOT NULL
)
"""
_FRAMES = """
CREATE TABLE IF NOT EXISTS frames (
    id INTEGER PRIMARY KEY,
    video_id INTEGER NOT NULL,
    time REAL NOT NULL,
    fingerprint TEXT NOT NULL,
    FOREIGN KEY(video_id) REFERENCES videos(id) ON DELETE CASCADE
)
"""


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

    def find_video(self, *, path: str) -> CachedVideo | None:
        connection = self.connection()
        row = connection.execute(
            """
            SELECT id, path, file_size, mtime_ns, fps, duration, sample_fps
            FROM videos
            WHERE path = ?
            """,
            (path,),
        ).fetchone()
        if row is None:
            return None
        return CachedVideo(
            id=row[0],
            path=row[1],
            file_size=row[2],
            mtime_ns=row[3],
            fps=row[4],
            duration=row[5],
            sample_fps=row[6],
        )

    def list_videos(self) -> tuple[CachedVideo, ...]:
        connection = self.connection()
        rows = connection.execute(
            """
            SELECT id, path, file_size, mtime_ns, fps, duration, sample_fps
            FROM videos
            ORDER BY id
            """,
        ).fetchall()
        videos: list[CachedVideo] = []
        for row in rows:
            videos.append(
                CachedVideo(
                    id=row[0],
                    path=row[1],
                    file_size=row[2],
                    mtime_ns=row[3],
                    fps=row[4],
                    duration=row[5],
                    sample_fps=row[6],
                ),
            )
        return tuple(videos)

    def list_frames(self) -> tuple[StoredFrame, ...]:
        connection = self.connection()
        rows = connection.execute(
            """
            SELECT video_id, time, fingerprint
            FROM frames
            ORDER BY video_id, time, id
            """,
        ).fetchall()
        frames: list[StoredFrame] = []
        for row in rows:
            frames.append(
                StoredFrame(
                    video_id=row[0],
                    time=row[1],
                    fingerprint=row[2],
                ),
            )
        return tuple(frames)

    def frame_count_for(self, *, paths: tuple[str, ...]) -> int:
        if len(paths) == 0:
            return 0
        connection = self.connection()
        placeholders = ",".join("?" for _ in paths)
        query = (
            "SELECT COUNT(*) FROM frames "
            "JOIN videos ON videos.id = frames.video_id "
            f"WHERE videos.path IN ({placeholders})"
        )
        row = connection.execute(query, paths).fetchone()
        if row is None:
            return 0
        return int(row[0])

    def resolved_path(self) -> str:
        return str(self._path)
