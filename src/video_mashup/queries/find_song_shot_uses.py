from video_mashup.queries.find_nearest_frame_time import FindNearestFrameTime
from video_mashup.value_objects.song_shot_uses import SongShotUses


class FindSongShotUses:
    def call(
        self, *, shots, settings, current_path: str, out_time: float,
        extra_path: str | None = None,
    ) -> SongShotUses:
        times_by_path = self._times(
            shots=shots, settings=settings, current_path=current_path, extra_path=extra_path,
        )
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
            finder = FindNearestFrameTime()
            source_time = finder.call(times=current_times, moment=out_time)
        return SongShotUses(
            source_time=source_time, partners=partners, uses=uses, video_cuts=video_cuts,
            earlier_by_path=self._earlier(shots=shots), times_by_path=times_by_path,
            pair_uses=settings.pair_uses,
        )

    def _times(self, *, shots, settings, current_path: str, extra_path: str | None):
        wanted = {current_path}
        if extra_path is not None:
            wanted.add(extra_path)
        for shot in shots:
            wanted.add(shot.video_path)
        for video in settings.videos:
            wanted.add(video.path)
        by_path = {}
        for video in settings.videos:
            by_path[video.path] = video
        grouped = settings.grouped
        times_by_path = {}
        for path in wanted:
            video = by_path.get(path)
            if video is None:
                continue
            times = []
            for frame in grouped.get(video.id, []):
                times.append(frame.time)
            ordered = sorted(times)
            times_by_path[path] = tuple(ordered)
        return times_by_path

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
        finder = FindNearestFrameTime()
        time_a = finder.call(times=times_a, moment=moment_a)
        time_b = finder.call(times=times_b, moment=moment_b)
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
