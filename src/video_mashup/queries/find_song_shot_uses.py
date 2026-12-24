from video_mashup.value_objects.frame_pair import FramePair


class FindSongShotUses:
    def call(self, *, shots, videos, grouped, current_path: str):
        times_by_path = self._times(videos=videos, grouped=grouped)
        partners = {}
        uses = {}
        index = 0
        while index < len(shots) - 1:
            shot = shots[index]
            following = shots[index + 1]
            index = index + 1
            self._record(
                partners=partners, uses=uses, times_by_path=times_by_path,
                path_a=shot.video_path, moment_a=shot.out_seconds,
                path_b=following.video_path, moment_b=following.in_seconds,
            )
        if len(shots) > 0:
            last = shots[-1]
            transition = last.transition_out
            if transition is not None:
                self._record(
                    partners=partners, uses=uses, times_by_path=times_by_path,
                    path_a=last.video_path, moment_a=last.out_seconds,
                    path_b=current_path, moment_b=transition.to_seconds,
                )
        return times_by_path, partners, uses

    def nearest(self, *, times, moment: float) -> float:
        best_time = times[0]
        best_gap = abs(best_time - moment)
        for frame_time in times:
            gap = abs(frame_time - moment)
            if gap < best_gap or (gap == best_gap and frame_time < best_time):
                best_time = frame_time
                best_gap = gap
        return best_time

    def partner(self, *, partners, path: str, frame_time: float, other_path: str):
        return partners.get((path, frame_time, other_path))

    def taken(self, *, partners, path: str, frame_time: float, other_path: str, source_time: float) -> bool:
        held = partners.get((path, frame_time, other_path))
        if held is None:
            return False
        if held == source_time:
            return False
        return True

    def uses_of(self, *, uses, path_a: str, time_a: float, path_b: str, time_b: float) -> int:
        pair = FramePair.ordered(path_a=path_a, time_a=time_a, path_b=path_b, time_b=time_b)
        count = uses.get(pair)
        if count is None:
            return 0
        return count

    def overlaps(self, *, earlier, landing: float, needed: float) -> int:
        end = landing + needed
        count = 0
        for start, stop in earlier:
            if landing < stop and start < end:
                count = count + 1
        return count

    def earlier(self, *, shots, video_path: str):
        found = []
        for shot in shots:
            if shot.video_path == video_path:
                found.append((shot.in_seconds, shot.out_seconds))
        return tuple(found)

    def holds(self, *, shots, videos, grouped) -> bool:
        times_by_path = self._times(videos=videos, grouped=grouped)
        partners = {}
        index = 0
        while index < len(shots) - 1:
            shot = shots[index]
            following = shots[index + 1]
            index = index + 1
            if shot.transition_out is None or shot.transition_out.type != "match":
                continue
            kept = self._fits(
                partners=partners, times_by_path=times_by_path,
                path_a=shot.video_path, moment_a=shot.out_seconds,
                path_b=following.video_path, moment_b=following.in_seconds,
            )
            if kept is False:
                return False
        return True

    def _times(self, *, videos, grouped):
        times_by_path = {}
        for video in videos:
            times = []
            for frame in grouped.get(video.id, []):
                times.append(frame.time)
            times_by_path[video.path] = tuple(times)
        return times_by_path

    def _record(self, *, partners, uses, times_by_path, path_a, moment_a, path_b, moment_b) -> None:
        times_a = times_by_path.get(path_a)
        times_b = times_by_path.get(path_b)
        if times_a is None or times_b is None or len(times_a) == 0 or len(times_b) == 0:
            return
        time_a = self.nearest(times=times_a, moment=moment_a)
        time_b = self.nearest(times=times_b, moment=moment_b)
        partners[(path_a, time_a, path_b)] = time_b
        partners[(path_b, time_b, path_a)] = time_a
        pair = FramePair.ordered(path_a=path_a, time_a=time_a, path_b=path_b, time_b=time_b)
        count = uses.get(pair)
        if count is None:
            uses[pair] = 1
        else:
            uses[pair] = count + 1

    def _fits(self, *, partners, times_by_path, path_a, moment_a, path_b, moment_b) -> bool:
        times_a = times_by_path.get(path_a)
        times_b = times_by_path.get(path_b)
        if times_a is None or times_b is None or len(times_a) == 0 or len(times_b) == 0:
            return True
        time_a = self.nearest(times=times_a, moment=moment_a)
        time_b = self.nearest(times=times_b, moment=moment_b)
        held_a = partners.get((path_a, time_a, path_b))
        held_b = partners.get((path_b, time_b, path_a))
        if held_a is not None and held_a != time_b:
            return False
        if held_b is not None and held_b != time_a:
            return False
        partners[(path_a, time_a, path_b)] = time_b
        partners[(path_b, time_b, path_a)] = time_a
        return True
