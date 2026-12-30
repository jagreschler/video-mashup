from video_mashup.value_objects.cached_video import UNGROUPED, CachedVideo


class FindGroups:
    def call(self, *, videos: tuple[CachedVideo, ...]) -> tuple[tuple[str, int], ...]:
        counts: dict[str, int] = {}
        ungrouped = 0
        for video in videos:
            if video.group is None:
                ungrouped = ungrouped + 1
                continue
            current = counts.get(video.group, 0)
            counts[video.group] = current + 1
        rows: list[tuple[str, int]] = []
        for name in sorted(counts):
            rows.append((name, counts[name]))
        if ungrouped > 0:
            rows.append((UNGROUPED, ungrouped))
        return tuple(rows)
