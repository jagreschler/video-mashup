from dataclasses import replace

from video_mashup.commands.read_video_dimensions import ReadVideoDimensions
from video_mashup.queries.find_make_videos import FindMakeVideos
from video_mashup.queries.find_orientation_videos import FindOrientationVideos
from video_mashup.queries.find_plan_videos import FindPlanVideos
from video_mashup.queries.keeps_dates_apart import KeepsDatesApart
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.value_objects.cached_video import CachedVideo


class NeedsDateWarning:
    def call(
        self, *, db_path: str, orientation: str, topic: str | None = None,
        folder: str | None = None, video_names: tuple[str, ...] = (),
    ) -> bool:
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
            frames = store.list_frames()
        names, scoped = self._scope(
            db_path=db_path, topic=topic, folder=folder, video_names=video_names, videos=videos,
        )
        if names is None:
            return False
        chosen = self._chosen(videos=scoped, frames=frames, names=names)
        if chosen is None:
            return False
        sized = self._sized(videos=chosen)
        finder = FindOrientationVideos()
        groups = finder.call(videos=sized, orientation=orientation)
        shaped = self._flatten(groups=groups)
        if len(shaped) < 2:
            return False
        checker = KeepsDatesApart()
        apart = checker.call(videos=shaped, different_dates=True)
        return apart is False

    def _scope(
        self, *, db_path: str, topic: str | None, folder: str | None,
        video_names: tuple[str, ...], videos: tuple[CachedVideo, ...],
    ) -> tuple[tuple[str, ...] | None, tuple[CachedVideo, ...]]:
        if len(video_names) > 0:
            return video_names, videos
        if topic is None:
            return None, videos
        lookup = FindMakeVideos()
        names = lookup.call(db_path=db_path, topic=topic, folder=folder)
        scoped = self._in_topic(videos=videos, topic=topic)
        return names, scoped

    def _in_topic(self, *, videos, topic: str):
        chosen = []
        for video in videos:
            if video.group == topic:
                chosen.append(video)
        return tuple(chosen)

    def _chosen(self, *, videos, frames, names: tuple[str, ...]):
        finder = FindPlanVideos()
        try:
            chosen = finder.call(videos=videos, frames=frames, names=names)
        except RuntimeError:
            return None
        return chosen

    def _sized(self, *, videos):
        reader = ReadVideoDimensions()
        filled = []
        for video in videos:
            filled.append(self._one_size(video=video, reader=reader))
        return tuple(filled)

    def _one_size(self, *, video: CachedVideo, reader: ReadVideoDimensions) -> CachedVideo:
        if video.width is not None and video.height is not None:
            return video
        dimensions = reader.call(path=video.path)
        if dimensions is None:
            return video
        return replace(video, width=dimensions[0], height=dimensions[1])

    def _flatten(self, *, groups):
        chosen = []
        for group in groups:
            for video in group:
                chosen.append(video)
        return tuple(chosen)
