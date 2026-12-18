from pathlib import Path

from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.stored_frame import StoredFrame


class FindPlanVideos:
    def call(
        self,
        *,
        videos: tuple[CachedVideo, ...],
        frames: tuple[StoredFrame, ...],
        names: tuple[str, ...],
    ) -> tuple[CachedVideo, ...]:
        available = self._with_frames(videos=videos, frames=frames)
        if len(names) == 0:
            chosen = available
        else:
            chosen = self._named(available=available, names=names)
        if len(chosen) < 2:
            raise RuntimeError("Need at least 2 videos with sampled frames")
        return chosen

    def _with_frames(
        self,
        *,
        videos: tuple[CachedVideo, ...],
        frames: tuple[StoredFrame, ...],
    ) -> tuple[CachedVideo, ...]:
        framed_ids = set()
        for frame in frames:
            framed_ids.add(frame.video_id)
        chosen: list[CachedVideo] = []
        for video in videos:
            if video.id in framed_ids:
                chosen.append(video)
        return tuple(chosen)

    def _named(
        self,
        *,
        available: tuple[CachedVideo, ...],
        names: tuple[str, ...],
    ) -> tuple[CachedVideo, ...]:
        chosen: list[CachedVideo] = []
        seen: set[int] = set()
        for name in names:
            video = self._match(available=available, name=name)
            if video.id in seen:
                continue
            seen.add(video.id)
            chosen.append(video)
        return tuple(chosen)

    def _match(
        self,
        *,
        available: tuple[CachedVideo, ...],
        name: str,
    ) -> CachedVideo:
        exact: list[CachedVideo] = []
        named: list[CachedVideo] = []
        expanded = Path(name).expanduser()
        resolved = str(expanded.resolve())
        for video in available:
            if video.path == name or video.path == resolved:
                exact.append(video)
                continue
            video_name = Path(video.path).name
            if video_name == name:
                named.append(video)
        if len(exact) == 1:
            return exact[0]
        if len(exact) > 1:
            raise RuntimeError(f"Video name is ambiguous: {name}")
        if len(named) == 1:
            return named[0]
        if len(named) > 1:
            raise RuntimeError(f"Video name is ambiguous: {name}")
        raise RuntimeError(f"Video not found in database: {name}")
