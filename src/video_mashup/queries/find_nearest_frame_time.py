import bisect


class FindNearestFrameTime:
    def call(self, *, times, moment: float) -> float:
        ordered = times
        if self._sorted(times=times) is False:
            ordered = sorted(times)
            ordered = tuple(ordered)
        index = bisect.bisect_left(ordered, moment)
        if index == 0:
            return ordered[0]
        if index == len(ordered):
            return ordered[-1]
        before = ordered[index - 1]
        after = ordered[index]
        if after == moment:
            return after
        gap_before = moment - before
        gap_after = after - moment
        if gap_after < gap_before:
            return after
        return before

    def _sorted(self, *, times) -> bool:
        index = 1
        while index < len(times):
            if times[index] < times[index - 1]:
                return False
            index = index + 1
        return True
