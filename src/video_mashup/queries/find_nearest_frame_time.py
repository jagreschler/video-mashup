import bisect


class FindNearestFrameTime:
    def call(self, *, times, moment: float) -> float:
        index = bisect.bisect_left(times, moment)
        if index == 0:
            return times[0]
        if index == len(times):
            return times[-1]
        before = times[index - 1]
        after = times[index]
        if after == moment:
            return after
        gap_before = moment - before
        gap_after = after - moment
        if gap_after < gap_before:
            return after
        return before
