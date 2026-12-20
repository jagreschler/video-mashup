from video_mashup.value_objects.cached_video import CachedVideo


class FindGroupVideos:
    def call(self, *, videos: tuple[CachedVideo, ...], group: str) -> tuple[str, ...]:
        paths: list[str] = []
        for video in videos:
            if video.group == group:
                paths.append(video.path)
        return tuple(sorted(paths))
