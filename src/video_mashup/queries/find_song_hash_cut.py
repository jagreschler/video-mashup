from video_mashup.queries.find_matched_pairs import FindMatchedPairs
from video_mashup.queries.find_song_shot_uses import FindSongShotUses
from video_mashup.queries.hamming_distance import HammingDistance


class FindSongHashCut:
    def call(self, *, current, out_time: float, videos, settings, needed: float, shots):
        reader = FindSongShotUses()
        uses = reader.call(
            shots=shots, settings=settings, current_path=current.path, out_time=out_time,
        )
        source_time = uses.source_time
        if source_time is None:
            return None
        grouped = settings.grouped
        source = self._frame_at(frames=grouped.get(current.id, []), time=source_time)
        if source is None:
            return None
        best = None
        hasher = HammingDistance()
        max_distance = settings.max_distance
        for video in videos:
            held = uses.partner(path=current.path, frame_time=source_time, other_path=video.path)
            earlier = uses.earlier(video_path=video.path)
            video_count = uses.cuts_between(path_a=current.path, path_b=video.path)
            for frame in grouped.get(video.id, []):
                landing = frame.time
                if video.duration - landing + 0.0005 < needed:
                    continue
                if held is not None and landing != held:
                    continue
                if held is None and uses.taken(
                    path=video.path, frame_time=landing, other_path=current.path, source_time=source_time,
                ) is True:
                    continue
                distance = hasher.call(left=source.fingerprint, right=frame.fingerprint)
                if distance > max_distance:
                    continue
                pair_count = self._pair_count(
                    uses=uses, settings=settings, path_a=current.path, time_a=source_time,
                    path_b=video.path, time_b=landing,
                )
                overlap = uses.overlaps(earlier=earlier, landing=landing, needed=needed)
                candidate = (pair_count, video_count, overlap, distance, video.path, landing, video)
                if best is None or candidate[:6] < best[:6]:
                    best = candidate
        if best is None:
            return None
        return best[6], best[5], best[3]

    def _pair_count(self, *, uses, settings, path_a, time_a, path_b, time_b) -> int:
        song_uses = uses.uses_of(path_a=path_a, time_a=time_a, path_b=path_b, time_b=time_b)
        pair_uses = settings.pair_uses
        if pair_uses is None:
            return song_uses
        finder = FindMatchedPairs()
        pair = finder._pair(path_a=path_a, time_a=time_a, path_b=path_b, time_b=time_b)
        saved = pair_uses.get(pair)
        if saved is None:
            return song_uses
        return saved + song_uses

    def _frame_at(self, *, frames, time: float):
        for frame in frames:
            if frame.time == time:
                return frame
        return None
