from video_mashup.repositories.cached_video_row import VIDEO_COLUMNS
from video_mashup.repositories.cached_video_row import cached_video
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

    def same_size_embedded_videos(
        self, *, video_id: int, file_size: int,
    ) -> tuple[CachedVideo, ...]:
        connection = self._store.connection()
        rows = connection.execute(
            f"SELECT {VIDEO_COLUMNS} FROM videos "
            "WHERE file_size = ? AND id != ? AND EXISTS ("
            "SELECT 1 FROM frames WHERE frames.video_id = videos.id "
            "AND frames.embedding IS NOT NULL LIMIT 1"
            ") ORDER BY id",
            (file_size, video_id),
        ).fetchall()
        videos: list[CachedVideo] = []
        for row in rows:
            videos.append(cached_video(row=row))
        return tuple(videos)

    def embeddings_for(self, *, video_id: int) -> tuple[tuple[float, bytes], ...]:
        connection = self._store.connection()
        cursor = connection.execute(
            "SELECT time, embedding FROM frames "
            "WHERE video_id = ? AND embedding IS NOT NULL "
            "ORDER BY time, id",
            (video_id,),
        )
        rows = cursor.fetchall()
        frames: list[tuple[float, bytes]] = []
        for row in rows:
            frames.append((float(row[0]), bytes(row[1])))
        return tuple(frames)

    def already_embedded_count(self, *, group: str | None) -> int:
        connection = self._store.connection()
        if group is None:
            cursor = connection.execute(
                "SELECT COUNT(*) FROM frames WHERE embedding IS NOT NULL",
            )
        else:
            cursor = connection.execute(
                "SELECT COUNT(*) FROM frames "
                "JOIN videos ON videos.id = frames.video_id "
                "WHERE frames.embedding IS NOT NULL AND videos.video_group = ?",
                (group,),
            )
        row = cursor.fetchone()
        if row is None:
            return 0
        return int(row[0])

    def save(self, *, embeddings: tuple[tuple[int, bytes], ...]) -> None:
        connection = self._store.connection()
        connection.execute("BEGIN")
        try:
            for frame_id, payload in embeddings:
                connection.execute(
                    "UPDATE frames SET embedding = ? WHERE id = ?",
                    (payload, frame_id),
                )
            connection.execute("COMMIT")
        except Exception:
            connection.execute("ROLLBACK")
            raise

    def load_by_video(
        self,
        *,
        video_ids: tuple[int, ...],
    ) -> dict[int, tuple[tuple[float, bytes], ...]]:
        loaded: dict[int, tuple[tuple[float, bytes], ...]] = {}
        for video_id in video_ids:
            loaded[video_id] = self.embeddings_for(video_id=video_id)
        return loaded

    def _missing_frames(self, *, video_id: int) -> tuple[tuple[int, float], ...]:
        connection = self._store.connection()
        cursor = connection.execute(
            "SELECT id, time FROM frames "
            "WHERE video_id = ? AND embedding IS NULL "
            "ORDER BY time, id",
            (video_id,),
        )
        rows = cursor.fetchall()
        frames: list[tuple[int, float]] = []
        for row in rows:
            frames.append((int(row[0]), float(row[1])))
        return tuple(frames)
