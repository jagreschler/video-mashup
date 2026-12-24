from dataclasses import dataclass


@dataclass(frozen=True)
class SongShotUses:
    times_by_path: dict
    partners: dict
    uses: dict
    video_cuts: dict
    earlier_by_path: dict

    def nearest(self, *, path: str, moment: float):
        times = self.times_by_path.get(path)
        if times is None or len(times) == 0:
            return None
        best_time = times[0]
        best_gap = abs(best_time - moment)
        for frame_time in times:
            gap = abs(frame_time - moment)
            if gap < best_gap or (gap == best_gap and frame_time < best_time):
                best_time = frame_time
                best_gap = gap
        return best_time

    def partner(self, *, path: str, frame_time: float, other_path: str):
        return self.partners.get((path, frame_time, other_path))

    def taken(self, *, path: str, frame_time: float, other_path: str, source_time: float) -> bool:
        held = self.partners.get((path, frame_time, other_path))
        if held is None:
            return False
        if held == source_time:
            return False
        return True

    def uses_of(self, *, path_a: str, time_a: float, path_b: str, time_b: float) -> int:
        left = (path_a, time_a)
        right = (path_b, time_b)
        if left <= right:
            pair = (path_a, time_a, path_b, time_b)
        else:
            pair = (path_b, time_b, path_a, time_a)
        count = self.uses.get(pair)
        if count is None:
            return 0
        return count

    def cuts_between(self, *, path_a: str, path_b: str) -> int:
        key = tuple(sorted((path_a, path_b)))
        count = self.video_cuts.get(key)
        if count is None:
            return 0
        return count

    def earlier(self, *, video_path: str):
        found = self.earlier_by_path.get(video_path)
        if found is None:
            return ()
        return found

    def overlaps(self, *, earlier, landing: float, needed: float) -> int:
        end = landing + needed
        count = 0
        for start, stop in earlier:
            if landing < stop and start < end:
                count = count + 1
        return count
