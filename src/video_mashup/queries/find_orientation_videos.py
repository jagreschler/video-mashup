from video_mashup.queries.find_video_orientation import FindVideoOrientation
from video_mashup.value_objects.cached_video import CachedVideo


class FindOrientationVideos:
    def call(
        self,
        *,
        videos: tuple[CachedVideo, ...],
        orientation: str | None,
    ) -> tuple[tuple[CachedVideo, ...], ...]:
        finder = FindVideoOrientation()
        buckets: dict[str, list[CachedVideo]] = {}
        unknown: list[CachedVideo] = []
        for video in videos:
            found = finder.call(width=video.width, height=video.height)
            if orientation is not None and found != orientation:
                continue
            if found is None:
                unknown.append(video)
                continue
            bucket = buckets.get(found)
            if bucket is None:
                buckets[found] = [video]
                continue
            bucket.append(video)
        groups: list[tuple[CachedVideo, ...]] = []
        for name in ("landscape", "portrait", "square"):
            bucket = buckets.get(name)
            if bucket is None:
                continue
            groups.append(tuple(bucket))
        if len(unknown) > 0:
            groups.append(tuple(unknown))
        return tuple(groups)
