from video_mashup.queries.find_nearest_scanned_frame import FindNearestScannedFrame
from video_mashup.value_objects.frame_pair import FramePair


class FindMatchedPairs:
    def call(self, *, shots, db_path: str):
        pairs = []
        finder = FindNearestScannedFrame()
        index = 0
        while index < len(shots) - 1:
            shot = shots[index]
            following = shots[index + 1]
            index = index + 1
            if shot.recap is True or following.recap is True:
                continue
            transition = shot.transition_out
            if transition is None:
                continue
            matched = transition.type == "match"
            if matched is False:
                continue
            if shot.video_path == following.video_path:
                continue
            left_time = finder.call(db_path=db_path, path=shot.video_path, moment=shot.out_seconds)
            right_time = finder.call(db_path=db_path, path=following.video_path, moment=following.in_seconds)
            pairs.append(self._pair(
                path_a=shot.video_path, time_a=left_time,
                path_b=following.video_path, time_b=right_time,
            ))
        return tuple(pairs)

    def _pair(self, *, path_a: str, time_a: float, path_b: str, time_b: float) -> FramePair:
        left = (path_a, time_a)
        right = (path_b, time_b)
        if left <= right:
            return FramePair(path_a=path_a, time_a=time_a, path_b=path_b, time_b=time_b)
        return FramePair(path_a=path_b, time_a=time_b, path_b=path_a, time_b=time_a)
