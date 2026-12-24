from video_mashup.value_objects.song_shot_uses import SongShotUses


class FindSongShotUses:
    def call(self, *, shots, videos, grouped, current_path: str, out_time: float) -> SongShotUses:
        times_by_path = self._times(shots=shots, videos=videos, grouped=grouped, current_path=current_path)
        partners = {}
        uses = {}
        video_cuts = {}
        for shot, following in zip(shots, shots[1:]):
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
        source_time = None
        current_times = times_by_path.get(current_path)
        if current_times is not None and len(current_times) > 0:
            source_time = self._nearest(times=current_times, moment=out_time)
        return SongShotUses(
            source_time=source_time, partners=partners, uses=uses,
            video_cuts=video_cuts, earlier_by_path=self._earlier(shots=shots),
        )

    def _times(self, *, shots, videos, grouped, current_path: str):
        wanted = {current_path}
        for shot in shots:
            wanted.add(shot.video_path)
        by_path = {}
        for video in videos:
            by_path[video.path] = video
        times_by_path = {}
        for path in wanted:
            video = by_path.get(path)
            if video is None:
                continue
            times = []
            for frame in grouped.get(video.id, []):
                times.append(frame.time)
            times_by_path[path] = tuple(times)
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

    def _earlier(self, *, shots):
        earlier_by_path = {}
        for shot in shots:
            found = earlier_by_path.get(shot.video_path)
            if found is None:
                earlier_by_path[shot.video_path] = ((shot.in_seconds, shot.out_seconds),)
            else:
                earlier_by_path[shot.video_path] = found + ((shot.in_seconds, shot.out_seconds),)
        return earlier_by_path

    def _record(self, *, partners, uses, video_cuts, times_by_path, path_a, moment_a, path_b, moment_b) -> None:
        times_a = times_by_path.get(path_a)
        times_b = times_by_path.get(path_b)
        if times_a is None or times_b is None or len(times_a) == 0 or len(times_b) == 0:
            return
        time_a = self._nearest(times=times_a, moment=moment_a)
        time_b = self._nearest(times=times_b, moment=moment_b)
        partners[(path_a, time_a, path_b)] = time_b
        partners[(path_b, time_b, path_a)] = time_a
        self._add(counts=uses, key=(path_a, time_a, path_b, time_b))
        self._add(counts=uses, key=(path_b, time_b, path_a, time_a))
        self._add(counts=video_cuts, key=(path_a, path_b))
        self._add(counts=video_cuts, key=(path_b, path_a))

    def _add(self, *, counts, key) -> None:
        count = counts.get(key)
        if count is None:
            counts[key] = 1
        else:
            counts[key] = count + 1
