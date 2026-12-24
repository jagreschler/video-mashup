from video_mashup.queries.find_nearest_frame_time import FindNearestFrameTime
from video_mashup.queries.find_song_shot_uses import FindSongShotUses


class KeepSongSavedCut:
    def call(
        self, *, refined_cuts, shots, videos, grouped, current, out_time: float,
        video_b, picked_time: float, needed: float,
    ) -> float:
        saved = self._cached(
            refined_cuts=refined_cuts, path_a=current.path, path_b=video_b.path,
            time_a=out_time, time_b=picked_time,
        )
        if saved is None:
            return picked_time
        if video_b.duration - saved + 0.0005 < needed:
            return picked_time
        if self._keeps(
            shots=shots, videos=videos, grouped=grouped, current=current,
            out_time=out_time, video_b=video_b, saved=saved,
        ) is True:
            return saved
        return picked_time

    def _cached(self, *, refined_cuts, path_a: str, path_b: str, time_a: float, time_b: float):
        if refined_cuts is None:
            return None
        found = refined_cuts.get((path_a, path_b, round(time_a, 3), round(time_b, 3)))
        if found is not None:
            return found.refined_in
        reverse = refined_cuts.get((path_b, path_a, round(time_b, 3), round(time_a, 3)))
        if reverse is None:
            return None
        return reverse.refined_out

    def _keeps(self, *, shots, videos, grouped, current, out_time, video_b, saved) -> bool:
        reader = FindSongShotUses()
        uses = reader.call(
            shots=shots, videos=videos, grouped=grouped, current_path=current.path, out_time=out_time,
        )
        source_time = uses.source_time
        if source_time is None:
            return False
        times = self._times(video=video_b, grouped=grouped)
        if len(times) == 0:
            return False
        finder = FindNearestFrameTime()
        landing = finder.call(times=times, moment=saved)
        held = uses.partner(path=current.path, frame_time=source_time, other_path=video_b.path)
        if held is not None and landing != held:
            return False
        if held is None and uses.taken(
            path=video_b.path, frame_time=landing, other_path=current.path, source_time=source_time,
        ) is True:
            return False
        return True

    def _times(self, *, video, grouped):
        times = []
        for frame in grouped.get(video.id, []):
            times.append(frame.time)
        ordered = sorted(times)
        return tuple(ordered)
