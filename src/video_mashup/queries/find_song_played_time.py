from video_mashup.queries.find_cached_refined_cut import FindCachedRefinedCut
from video_mashup.queries.find_nearest_frame_time import FindNearestFrameTime


class FindSongPlayedTime:
    def call(
        self, *, settings, uses, current, out_time: float, video_b, picked_time: float, needed: float,
        count: bool = False,
    ) -> float:
        finder = FindCachedRefinedCut()
        saved = finder.call(
            refined_cuts=settings.refined_cuts, path_a=current.path, path_b=video_b.path,
            time_a=out_time, time_b=picked_time,
        )
        played = picked_time
        if saved is not None:
            played = saved.refined_in
            if saved.path_a == video_b.path and saved.path_b == current.path:
                played = saved.refined_out
            if video_b.duration - played + 0.0005 < needed:
                played = picked_time
            else:
                kept = self._keeps(uses=uses, current=current, video_b=video_b, played=played)
                if kept is False:
                    played = picked_time
        if count is False:
            return played
        times = uses.times_by_path.get(video_b.path)
        if times is None or len(times) == 0:
            return played
        nearest = FindNearestFrameTime()
        counted = nearest.call(times=times, moment=played)
        return counted

    def _keeps(self, *, uses, current, video_b, played: float) -> bool:
        source_time = uses.source_time
        if source_time is None:
            return False
        times = uses.times_by_path.get(video_b.path)
        if times is None or len(times) == 0:
            return False
        finder = FindNearestFrameTime()
        landing = finder.call(times=times, moment=played)
        allowed = uses.allows(
            path_a=current.path, time_a=source_time, path_b=video_b.path, time_b=landing,
        )
        return allowed
