import filecmp
from pathlib import Path

from video_mashup.value_objects.cached_video import CachedVideo


class FindIdenticalStoredVideo:
    def call(
        self, *, path: str, file_size: int, sample_fps: float, videos: tuple[CachedVideo, ...],
    ) -> CachedVideo | None:
        for video in videos:
            if video.path == path:
                continue
            if video.file_size != file_size:
                continue
            if video.sample_fps != sample_fps:
                continue
            stored = Path(video.path)
            if stored.is_file() is False:
                continue
            stat = stored.stat()
            if stat.st_size != video.file_size:
                continue
            if stat.st_mtime_ns != video.mtime_ns:
                continue
            same = filecmp.cmp(path, video.path, shallow=False)
            if same is True:
                return video
        return None
