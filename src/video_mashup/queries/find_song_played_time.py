from video_mashup.queries.find_cached_refined_cut import FindCachedRefinedCut
from video_mashup.queries.find_nearest_frame_time import FindNearestFrameTime


class FindSongPlayedTime:
    def call(
        self, *, settings, uses, current, out_time: float, video_b, picked_time: float, needed: float,
    ) -> float:
        finder = FindCachedRefinedCut()
        saved = finder.call(
            refined_cuts=settings.refined_cuts, path_a=current.path, path_b=video_b.path,
            time_a=out_time, time_b=picked_time,
        )
        if saved is None:
            return picked_time
        played = saved.refined_in
        if video_b.duration - played + 0.0005 < needed:
            return picked_time
        earliest = uses.earliest_start(path=video_b.path)
        if played + 0.0005 < earliest:
            return picked_time
        kept = self._keeps(uses=uses, current=current, video_b=video_b, played=played)
        if kept is True:
            return played
        return picked_time

    def scanned_time(self, *, uses, path: str, moment: float) -> float:
        times = uses.times_by_path.get(path)
        if times is None or len(times) == 0:
            return moment
        finder = FindNearestFrameTime()
        nearest = finder.call(times=times, moment=moment)
        return nearest

    def _keeps(self, *, uses, current, video_b, played: float) -> bool:
        source_time = uses.source_time
        if source_time is None:
            return False
        landing = self.scanned_time(uses=uses, path=video_b.path, moment=played)
        times = uses.times_by_path.get(video_b.path)
        if times is None or len(times) == 0:
            return False
        allowed = uses.allows(
            path_a=current.path, time_a=source_time, path_b=video_b.path, time_b=landing,
        )
        return allowed
