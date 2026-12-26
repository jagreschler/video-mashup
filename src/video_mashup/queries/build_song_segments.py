from video_mashup.value_objects.song_segment import SongSegment


class BuildSongSegments:
    def call(
        self, *, cuts: tuple[float, ...], duration_seconds: float,
        speaking_ranges: tuple[tuple[float, float], ...] = (),
    ) -> tuple[SongSegment, ...]:
        points = [0.0]
        for cut in cuts:
            points.append(cut)
        points.append(duration_seconds)
        segments = []
        for index in range(len(points) - 1):
            start = points[index]
            end = points[index + 1]
            quiet = self._overlaps(start=start, end=end, speaking_ranges=speaking_ranges)
            segments.append(SongSegment(start_seconds=start, end_seconds=end, speaking=quiet))
        return tuple(segments)

    def _overlaps(
        self, *, start: float, end: float, speaking_ranges: tuple[tuple[float, float], ...],
    ) -> bool:
        for range_start, range_end in speaking_ranges:
            if start < range_end and range_start < end:
                return True
        return False
