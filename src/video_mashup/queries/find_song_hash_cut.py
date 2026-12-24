from video_mashup.queries.find_song_pair_count import FindSongPairCount
from video_mashup.queries.hamming_distance import HammingDistance


class FindSongHashCut:
    def call(
        self, *, current, out_time: float, videos, grouped, max_distance: int, needed: float, near: bool,
        pair_counts=None,
    ):
        source = self._nearest_frame(frames=grouped.get(current.id, []), time=out_time)
        if source is None:
            return None
        best = None
        hasher = HammingDistance()
        counter = FindSongPairCount()
        for video in videos:
            count = counter.call(pair_counts=pair_counts, path_a=current.path, path_b=video.path)
            for frame in grouped.get(video.id, []):
                if video.duration - frame.time + 0.0005 < needed:
                    continue
                if near is True and frame.time > 20.0 + 0.0005:
                    continue
                distance = hasher.call(left=source.fingerprint, right=frame.fingerprint)
                if distance > max_distance:
                    continue
                candidate = (count, distance, video.path, frame.time, video)
                if best is None or candidate[:4] < best[:4]:
                    best = candidate
        if best is None:
            return None
        return best[4], best[3], best[1]

    def _nearest_frame(self, *, frames, time: float):
        best = None
        best_gap = None
        for frame in frames:
            gap = abs(frame.time - time)
            if best is None or gap < best_gap:
                best = frame
                best_gap = gap
        return best
