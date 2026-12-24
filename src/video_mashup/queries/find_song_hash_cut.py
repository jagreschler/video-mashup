from video_mashup.queries.hamming_distance import HammingDistance


class FindSongHashCut:
    def call(self, *, current, out_time: float, videos, grouped, max_distance: int, needed: float, cursors, near: bool):
        source = self._nearest_frame(frames=grouped.get(current.id, []), time=out_time)
        if source is None:
            return None
        best = None
        hasher = HammingDistance()
        for video in videos:
            floor = 0.0
            if cursors is not None:
                floor = cursors.get(video.path, 0.0)
            for frame in grouped.get(video.id, []):
                if frame.time + 0.0005 < floor:
                    continue
                if video.duration - frame.time + 0.0005 < needed:
                    continue
                if near is True and frame.time > floor + 20.0 + 0.0005:
                    continue
                distance = hasher.call(left=source.fingerprint, right=frame.fingerprint)
                if distance > max_distance:
                    continue
                candidate = (distance, video.path, frame.time, video)
                if best is None or candidate[:3] < best[:3]:
                    best = candidate
        if best is None:
            return None
        return best[3], best[2], best[0]

    def _nearest_frame(self, *, frames, time: float):
        best = None
        best_gap = None
        for frame in frames:
            gap = abs(frame.time - time)
            if best is None or gap < best_gap:
                best = frame
                best_gap = gap
        return best
