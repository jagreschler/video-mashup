class FindLongSongDurations:
    def call(self, *, durations: tuple[float, ...], photo_under: float) -> tuple[float, ...]:
        kept: list[float] = []
        for duration in durations:
            if duration + 0.0005 >= photo_under:
                kept.append(duration)
        return tuple(kept)
