from video_mashup.value_objects.song_template import SongTemplate


class ExtractSongCuts:
    def call(
        self, *, template: SongTemplate,
    ) -> tuple[tuple[float, ...], tuple[tuple[float, float], ...]]:
        cuts = self._cuts(template=template)
        speaking = self._speaking(template=template)
        return cuts, speaking

    def _cuts(self, *, template: SongTemplate) -> tuple[float, ...]:
        limit = round(template.duration_seconds, 3)
        found: set[float] = set()
        for segment in template.segments:
            self._add_cut(found=found, value=segment.start_seconds, limit=limit)
            self._add_cut(found=found, value=segment.end_seconds, limit=limit)
        ordered = list(found)
        ordered.sort()
        return tuple(ordered)

    def _add_cut(self, *, found: set[float], value: float, limit: float) -> None:
        stamp = round(value, 3)
        if stamp <= 0.0:
            return
        if stamp >= limit:
            return
        found.add(stamp)

    def _speaking(self, *, template: SongTemplate) -> tuple[tuple[float, float], ...]:
        ranges = []
        for segment in template.segments:
            if segment.speaking is False:
                continue
            start = round(segment.start_seconds, 3)
            end = round(segment.end_seconds, 3)
            ranges.append((start, end))
        return tuple(ranges)
