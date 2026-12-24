from video_mashup.queries.find_song_played_time import FindSongPlayedTime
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
        player = FindSongPlayedTime()
        for video in videos:
            held = uses.partner(path=current.path, frame_time=source_time, other_path=video.path)
            earlier = uses.earlier(video_path=video.path)
            video_count = uses.cuts_between(path_a=current.path, path_b=video.path)
            for frame in grouped.get(video.id, []):
                landing = frame.time
                if video.duration - landing + 0.0005 < needed:
                    continue
                earliest = uses.earliest_start(path=video.path)
                if landing + 0.0005 < earliest:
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
                played = player.call(
                    settings=settings, uses=uses, current=current, out_time=out_time,
                    video_b=video, picked_time=landing, needed=needed,
                )
                counted = player.scanned_time(uses=uses, path=video.path, moment=played)
                pair_count = uses.uses_of(
                    path_a=current.path, time_a=source_time, path_b=video.path, time_b=counted,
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
