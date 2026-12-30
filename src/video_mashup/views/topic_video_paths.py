from video_mashup.value_objects.cached_video import UNGROUPED, CachedVideo


class TopicVideoPaths:
    def call(self, *, videos: tuple[CachedVideo, ...], topic: str) -> tuple[str, ...]:
        paths = []
        for video in videos:
            group = video.group
            if group is None:
                group = UNGROUPED
            if group == topic:
                paths.append(video.path)
        return tuple(paths)
