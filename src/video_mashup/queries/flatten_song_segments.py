from video_mashup.value_objects.song_segment import SongSegment

_TOLERANCE = 0.000001
_MIN_SPAN = 0.01


class FlattenSongSegments:
    def call(self, *, segments: tuple[SongSegment, ...]) -> tuple[SongSegment, ...]:
        if len(segments) == 0:
            return ()
        valid = self._valid(segments=segments)
        if self._has_overlap(segments=valid) is False:
            return segments
        points = self._points(segments=valid)
        flat: list[SongSegment] = []
        index = 0
        while index < len(points) - 1:
            left = points[index]
            right = points[index + 1]
            span = right - left
            if span >= _MIN_SPAN:
                midpoint = (left + right) / 2.0
                covering = self._covering(segments=valid, midpoint=midpoint)
                if len(covering) > 0:
                    speaking = self._any_speaking(segments=covering)
                    piece = SongSegment(start_seconds=left, end_seconds=right, speaking=speaking)
                    flat.append(piece)
            index = index + 1
        return tuple(flat)

    def _valid(self, *, segments: tuple[SongSegment, ...]) -> tuple[SongSegment, ...]:
        kept: list[SongSegment] = []
        for segment in segments:
            if segment.end_seconds > segment.start_seconds:
                kept.append(segment)
        return tuple(kept)

    def _has_overlap(self, *, segments: tuple[SongSegment, ...]) -> bool:
        index = 0
        while index < len(segments):
            other = index + 1
            while other < len(segments):
                if self._overlaps(left=segments[index], right=segments[other]) is True:
                    return True
                other = other + 1
            index = index + 1
        return False

    def _overlaps(self, *, left: SongSegment, right: SongSegment) -> bool:
        left_start = round(left.start_seconds, 3)
        left_end = round(left.end_seconds, 3)
        right_start = round(right.start_seconds, 3)
        right_end = round(right.end_seconds, 3)
        left_before_right_end = left_start < right_end
        right_before_left_end = right_start < left_end
        if left_before_right_end is True and right_before_left_end is True:
            return True
        return False

    def _points(self, *, segments: tuple[SongSegment, ...]) -> list[float]:
        unique: set[float] = set()
        for segment in segments:
            start = round(segment.start_seconds, 3)
            end = round(segment.end_seconds, 3)
            unique.add(start)
            unique.add(end)
        ordered = list(unique)
        ordered.sort()
        return ordered

    def _covering(
        self, *, segments: tuple[SongSegment, ...], midpoint: float,
    ) -> tuple[SongSegment, ...]:
        found: list[SongSegment] = []
        for segment in segments:
            if self._covers(segment=segment, midpoint=midpoint) is True:
                found.append(segment)
        return tuple(found)

    def _covers(self, *, segment: SongSegment, midpoint: float) -> bool:
        start = round(segment.start_seconds, 3)
        end = round(segment.end_seconds, 3)
        after_start = midpoint + _TOLERANCE >= start
        before_end = midpoint - _TOLERANCE <= end
        if after_start is True and before_end is True:
            return True
        return False

    def _any_speaking(self, *, segments: tuple[SongSegment, ...]) -> bool:
        for segment in segments:
            if segment.speaking is True:
                return True
        return False
