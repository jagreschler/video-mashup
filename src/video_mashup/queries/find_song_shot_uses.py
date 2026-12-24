from video_mashup.value_objects.song_shot_uses import SongShotUses

_TIMES = {}


class FindSongShotUses:
    def call(self, *, shots, videos, grouped, current_path: str) -> SongShotUses:
        times_by_path = self._times(videos=videos, grouped=grouped)
        partners = {}
        uses = {}
        video_cuts = {}
        earlier_by_path = {}
        index = 0
        while index < len(shots) - 1:
            shot = shots[index]
            following = shots[index + 1]
            index = index + 1
            self._record(
                partners=partners, uses=uses, video_cuts=video_cuts, times_by_path=times_by_path,
                path_a=shot.video_path, moment_a=shot.out_seconds,
                path_b=following.video_path, moment_b=following.in_seconds,
            )
        if len(shots) > 0:
            last = shots[-1]
            transition = last.transition_out
            if transition is not None:
                self._record(
                    partners=partners, uses=uses, video_cuts=video_cuts, times_by_path=times_by_path,
                    path_a=last.video_path, moment_a=last.out_seconds,
                    path_b=current_path, moment_b=transition.to_seconds,
                )
        for shot in shots:
            found = earlier_by_path.get(shot.video_path)
            if found is None:
                earlier_by_path[shot.video_path] = ((shot.in_seconds, shot.out_seconds),)
            else:
                earlier_by_path[shot.video_path] = found + ((shot.in_seconds, shot.out_seconds),)
        return SongShotUses(
            times_by_path=times_by_path, partners=partners, uses=uses,
            video_cuts=video_cuts, earlier_by_path=earlier_by_path,
        )

    def _times(self, *, videos, grouped):
        paths = []
        for video in videos:
            paths.append(video.path)
        key = (id(grouped), tuple(paths))
        cached = _TIMES.get(key)
        if cached is not None and cached[0] is grouped:
            return cached[1]
        times_by_path = {}
        for video in videos:
            times = []
            for frame in grouped.get(video.id, []):
                times.append(frame.time)
            times_by_path[video.path] = tuple(times)
        _TIMES[key] = (grouped, times_by_path)
        return times_by_path

    def _nearest(self, *, times, moment: float) -> float:
        best_time = times[0]
        best_gap = abs(best_time - moment)
        for frame_time in times:
            gap = abs(frame_time - moment)
            if gap < best_gap or (gap == best_gap and frame_time < best_time):
                best_time = frame_time
                best_gap = gap
        return best_time

    def _record(self, *, partners, uses, video_cuts, times_by_path, path_a, moment_a, path_b, moment_b) -> None:
        times_a = times_by_path.get(path_a)
        times_b = times_by_path.get(path_b)
        if times_a is None or times_b is None or len(times_a) == 0 or len(times_b) == 0:
            return
        time_a = self._nearest(times=times_a, moment=moment_a)
        time_b = self._nearest(times=times_b, moment=moment_b)
        partners[(path_a, time_a, path_b)] = time_b
        partners[(path_b, time_b, path_a)] = time_a
        left = (path_a, time_a)
        right = (path_b, time_b)
        if left <= right:
            pair = (path_a, time_a, path_b, time_b)
        else:
            pair = (path_b, time_b, path_a, time_a)
        count = uses.get(pair)
        if count is None:
            uses[pair] = 1
        else:
            uses[pair] = count + 1
        key = tuple(sorted((path_a, path_b)))
        video_count = video_cuts.get(key)
        if video_count is None:
            video_cuts[key] = 1
        else:
            video_cuts[key] = video_count + 1
