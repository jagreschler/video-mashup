from video_mashup.queries.find_song_shot_uses import FindSongShotUses
from video_mashup.queries.hamming_distance import HammingDistance


class FindSongHashCut:
    def call(self, *, current, out_time: float, videos, grouped, max_distance: int, needed: float, shots):
        source = self._nearest_frame(frames=grouped.get(current.id, []), time=out_time)
        if source is None:
            return None
        best = None
        hasher = HammingDistance()
        uses = FindSongShotUses()
        for video in videos:
            pair_count, earlier = uses.call(shots=shots, current_path=current.path, video_path=video.path)
            for frame in grouped.get(video.id, []):
                if video.duration - frame.time + 0.0005 < needed:
                    continue
                distance = hasher.call(left=source.fingerprint, right=frame.fingerprint)
                if distance > max_distance:
                    continue
                overlap = uses.overlaps(earlier=earlier, landing=frame.time, needed=needed)
                candidate = (pair_count, overlap, distance, video.path, frame.time, video)
                if best is None or candidate[:5] < best[:5]:
                    best = candidate
        if best is None:
            return None
        return best[5], best[4], best[2]

    def _nearest_frame(self, *, frames, time: float):
        best = None
        best_gap = None
        for frame in frames:
            gap = abs(frame.time - time)
            if best is None or gap < best_gap:
                best = frame
                best_gap = gap
        return best
