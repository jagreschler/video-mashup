from pathlib import Path

from video_mashup.value_objects.cached_video import CachedVideo


class FindMissingVideos:
    def call(
        self,
        *,
        videos: tuple[CachedVideo, ...],
        folder: Path | None,
    ) -> tuple[CachedVideo, ...]:
        missing: list[CachedVideo] = []
        for video in videos:
            if self._in_scope(video=video, folder=folder) is False:
                continue
            path = Path(video.path)
            if path.is_file() is False:
                missing.append(video)
        return tuple(missing)

    def _in_scope(self, *, video: CachedVideo, folder: Path | None) -> bool:
        if folder is None:
            return True
        resolved = Path(video.path).resolve()
        return resolved.is_relative_to(folder)
