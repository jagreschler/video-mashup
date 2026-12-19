from video_mashup.value_objects.song_cuts import SongCuts


class BuildSongDurations:
    def call(self, *, song: SongCuts) -> tuple[float, ...]:
        if len(song.cuts) == 0:
            if song.duration_seconds > 0:
                return (round(song.duration_seconds, 3),)
            raise ValueError("Song duration must be greater than 0")
        points = [0.0]
        for cut in song.cuts:
            points.append(cut)
        points.append(song.duration_seconds)
        intervals = []
        for index in range(len(points) - 1):
            intervals.append(round(points[index + 1] - points[index], 3))
        if len(intervals) >= 2 and intervals[-1] < 0.5:
            merged = round(intervals[-2] + intervals[-1], 3)
            intervals[-2] = merged
            intervals.pop()
        return tuple(intervals)
