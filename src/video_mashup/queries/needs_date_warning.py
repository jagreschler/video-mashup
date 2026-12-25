from video_mashup.commands.read_video_dimensions import ReadVideoDimensions
from video_mashup.queries.find_make_videos import FindMakeVideos
from video_mashup.queries.find_orientation_videos import FindOrientationVideos
from video_mashup.queries.find_plan_videos import FindPlanVideos
from video_mashup.queries.keeps_dates_apart import KeepsDatesApart
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.value_objects.cached_video import CachedVideo


class NeedsDateWarning:
    def call(
        self, *, db_path: str, topic: str, folder: str | None, orientation: str, different_dates: bool,
    ) -> bool:
        if different_dates is False:
            return False
        lookup = FindMakeVideos()
        names = lookup.call(db_path=db_path, topic=topic, folder=folder)
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
            frames = store.list_frames()
        scoped = self._in_topic(videos=videos, topic=topic)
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
        if apart is True:
            return False
        return True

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
        except RuntimeError as error:
            message = str(error)
            if message == "Need at least 2 videos with sampled frames":
                return None
            raise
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
        return CachedVideo(
            id=video.id, path=video.path, file_size=video.file_size, mtime_ns=video.mtime_ns,
            fps=video.fps, duration=video.duration, sample_fps=video.sample_fps, group=video.group,
            width=dimensions[0], height=dimensions[1],
        )

    def _flatten(self, *, groups):
        chosen = []
        for group in groups:
            for video in group:
                chosen.append(video)
        return tuple(chosen)
