from video_mashup.repositories.cached_video_row import VIDEO_COLUMNS
from video_mashup.repositories.cached_video_row import cached_video
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.value_objects.cached_video import CachedVideo


class FindSameSizeVideos:
    def __init__(self, *, store: FingerprintStore) -> None:
        self._store = store

    def call(self, *, path: str, file_size: int) -> tuple[CachedVideo, ...]:
        connection = self._store.connection()
        rows = connection.execute(
            f"SELECT {VIDEO_COLUMNS} FROM videos WHERE file_size = ? AND path != ? ORDER BY id",
            (file_size, path),
        ).fetchall()
        videos: list[CachedVideo] = []
        for row in rows:
            videos.append(cached_video(row=row))
        return tuple(videos)
