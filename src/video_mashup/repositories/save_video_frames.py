import sqlite3

from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.value_objects.frame_fingerprint import FrameFingerprint


class SaveVideoFrames:
    def call(
        self,
        *,
        store: FingerprintStore,
        path: str,
        file_size: int,
        mtime_ns: int,
        fps: float,
        duration: float,
        sample_fps: float,
        frames: tuple[FrameFingerprint, ...],
        width: int | None = None,
        height: int | None = None,
    ) -> None:
        connection = store.connection()
        connection.execute("BEGIN")
        try:
            video_id = self._upsert_video(
                connection=connection,
                path=path,
                file_size=file_size,
                mtime_ns=mtime_ns,
                fps=fps,
                duration=duration,
                sample_fps=sample_fps,
                width=width,
                height=height,
            )
            connection.execute("DELETE FROM frames WHERE video_id = ?", (video_id,))
            for frame in frames:
                connection.execute(
                    "INSERT INTO frames (video_id, time, fingerprint) VALUES (?, ?, ?)",
                    (video_id, frame.time, frame.fingerprint),
                )
            connection.execute("COMMIT")
        except Exception:
            connection.execute("ROLLBACK")
            raise

    def _upsert_video(
        self,
        *,
        connection: sqlite3.Connection,
        path: str,
        file_size: int,
        mtime_ns: int,
        fps: float,
        duration: float,
        sample_fps: float,
        width: int | None,
        height: int | None,
    ) -> int:
        connection.execute(
            """
            INSERT INTO videos (path, file_size, mtime_ns, fps, duration, sample_fps, width, height)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(path) DO UPDATE SET
                file_size = excluded.file_size,
                mtime_ns = excluded.mtime_ns,
                fps = excluded.fps,
                duration = excluded.duration,
                sample_fps = excluded.sample_fps,
                width = excluded.width,
                height = excluded.height
            """,
            (path, file_size, mtime_ns, fps, duration, sample_fps, width, height),
        )
        row = connection.execute(
            "SELECT id FROM videos WHERE path = ?",
            (path,),
        ).fetchone()
        return int(row[0])
