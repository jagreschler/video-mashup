from pathlib import Path

from video_mashup.value_objects.cached_video import CachedVideo


class FindForgetVideos:
    def call(
        self,
        *,
        videos: tuple[CachedVideo, ...],
        path: str | None,
        group: str | None,
    ) -> tuple[CachedVideo, ...]:
        target = None
        if path is not None:
            target = Path(path).expanduser().resolve()
        matched: list[CachedVideo] = []
        for video in videos:
            if group is not None and video.group != group:
                continue
            if target is not None and self._path_matches(video=video, target=target) is False:
                continue
            matched.append(video)
        return tuple(matched)

    def _path_matches(self, *, video: CachedVideo, target: Path) -> bool:
        stored = Path(video.path).expanduser().resolve()
        if stored == target:
            return True
        return stored.is_relative_to(target)
