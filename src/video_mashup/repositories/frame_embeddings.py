from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.value_objects.cached_video import CachedVideo


class FrameEmbeddings:
    def __init__(self, *, store: FingerprintStore) -> None:
        self._store = store

    def pending_videos(
        self,
        *,
        group: str | None,
    ) -> tuple[tuple[CachedVideo, tuple[tuple[int, float], ...]], ...]:
        videos = self._store.list_videos()
        pending: list[tuple[CachedVideo, tuple[tuple[int, float], ...]]] = []
        for video in videos:
            if group is not None and video.group != group:
                continue
            frames = self._missing_frames(video_id=video.id)
            if len(frames) == 0:
                continue
            pending.append((video, frames))
        return tuple(pending)

    def already_embedded_count(self, *, group: str | None) -> int:
        connection = self._store.connection()
        if group is None:
            row = connection.execute(
                "SELECT COUNT(*) FROM frames WHERE embedding IS NOT NULL",
            ).fetchone()
        else:
            row = connection.execute(
                "SELECT COUNT(*) FROM frames "
                "JOIN videos ON videos.id = frames.video_id "
                "WHERE frames.embedding IS NOT NULL AND videos.video_group = ?",
                (group,),
            ).fetchone()
        if row is None:
            return 0
        return int(row[0])

    def save(
        self,
        *,
        video_id: int,
        embeddings: tuple[tuple[int, bytes], ...],
    ) -> None:
        connection = self._store.connection()
        connection.execute("BEGIN")
        try:
            for frame_index, payload in embeddings:
                connection.execute(
                    "UPDATE frames SET embedding = ? WHERE video_id = ? AND frame_index = ?",
                    (payload, video_id, frame_index),
                )
            connection.execute("COMMIT")
        except Exception:
            connection.execute("ROLLBACK")
            raise

    def _missing_frames(self, *, video_id: int) -> tuple[tuple[int, float], ...]:
        connection = self._store.connection()
        rows = connection.execute(
            "SELECT frame_index, time FROM frames "
            "WHERE video_id = ? AND embedding IS NULL "
            "ORDER BY frame_index, time, id",
            (video_id,),
        ).fetchall()
        frames: list[tuple[int, float]] = []
        for row in rows:
            frames.append((int(row[0]), float(row[1])))
        return tuple(frames)
