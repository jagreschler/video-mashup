from video_mashup.queries.is_short_cut import IsShortCut


class FindLongSongDurations:
    def call(self, *, durations: tuple[float, ...], photo_under: float) -> tuple[float, ...]:
        checker = IsShortCut()
        kept: list[float] = []
        for duration in durations:
            short = checker.call(duration=duration, photo_under=photo_under)
            if short is False:
                kept.append(duration)
        return tuple(kept)
