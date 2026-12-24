from video_mashup.queries.find_song_shot_uses import FindSongShotUses
from video_mashup.queries.hamming_distance import HammingDistance


class FindSongHashCut:
    def call(self, *, current, out_time: float, videos, library, grouped, max_distance: int, needed: float, shots):
        reader = FindSongShotUses()
        uses = reader.call(shots=shots, videos=library, grouped=grouped, current_path=current.path)
        source_time = uses.nearest(path=current.path, moment=out_time)
        if source_time is None:
            return None
        source = self._frame_at(frames=grouped.get(current.id, []), time=source_time)
        if source is None:
            return None
        best = None
        hasher = HammingDistance()
        for video in videos:
            held = uses.partner(path=current.path, frame_time=source_time, other_path=video.path)
            earlier = uses.earlier(video_path=video.path)
            video_count = uses.cuts_between(path_a=current.path, path_b=video.path)
            check_taken = held is None and len(uses.partners) > 0
            for frame in grouped.get(video.id, []):
                landing = frame.time
                if video.duration - landing + 0.0005 < needed:
                    continue
                if held is not None and landing != held:
                    continue
                if check_taken is True and uses.taken(
                    path=video.path, frame_time=landing, other_path=current.path, source_time=source_time,
                ) is True:
                    continue
                distance = hasher.call(left=source.fingerprint, right=frame.fingerprint)
                if distance > max_distance:
                    continue
                pair_count = 0
                if len(uses.uses) > 0:
                    pair_count = uses.uses_of(
                        path_a=current.path, time_a=source_time, path_b=video.path, time_b=landing,
                    )
                overlap = uses.overlaps(earlier=earlier, landing=landing, needed=needed)
                candidate = (pair_count, video_count, overlap, distance, video.path, landing, video)
                if best is None or candidate[:6] < best[:6]:
                    best = candidate
        if best is None:
            return None
        return best[6], best[5], best[3]

    def _frame_at(self, *, frames, time: float):
        for frame in frames:
            if frame.time == time:
                return frame
        return None
