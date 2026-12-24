from video_mashup.queries.find_song_shot_uses import FindSongShotUses
from video_mashup.queries.hamming_distance import HammingDistance


class FindSongHashCut:
    def call(self, *, current, out_time: float, videos, library, grouped, max_distance: int, needed: float, shots):
        reader = FindSongShotUses()
        times_by_path, partners, uses = reader.call(
            shots=shots, videos=library, grouped=grouped, current_path=current.path,
        )
        source_times = times_by_path.get(current.path)
        if source_times is None or len(source_times) == 0:
            return None
        source_time = reader.nearest(times=source_times, moment=out_time)
        source = self._frame_at(frames=grouped.get(current.id, []), time=source_time)
        if source is None:
            return None
        best = None
        hasher = HammingDistance()
        for video in videos:
            held = reader.partner(
                partners=partners, path=current.path, frame_time=source_time, other_path=video.path,
            )
            earlier = reader.earlier(shots=shots, video_path=video.path)
            for frame in grouped.get(video.id, []):
                landing = frame.time
                if held is not None and landing != held:
                    continue
                if held is None and reader.taken(
                    partners=partners, path=video.path, frame_time=landing,
                    other_path=current.path, source_time=source_time,
                ) is True:
                    continue
                if video.duration - landing + 0.0005 < needed:
                    continue
                distance = hasher.call(left=source.fingerprint, right=frame.fingerprint)
                if distance > max_distance:
                    continue
                pair_count = reader.uses_of(
                    uses=uses, path_a=current.path, time_a=source_time, path_b=video.path, time_b=landing,
                )
                overlap = reader.overlaps(earlier=earlier, landing=landing, needed=needed)
                candidate = (pair_count, overlap, distance, video.path, landing, video)
                if best is None or candidate[:5] < best[:5]:
                    best = candidate
        if best is None:
            return None
        return best[5], best[4], best[2]

    def _frame_at(self, *, frames, time: float):
        for frame in frames:
            if frame.time == time:
                return frame
        return None
