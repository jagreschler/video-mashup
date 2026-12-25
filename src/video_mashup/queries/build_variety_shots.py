import json

from video_mashup.errors.not_enough_content_error import NotEnoughContentError
from video_mashup.queries.walk_variety_shots import WalkVarietyShots
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot


class BuildVarietyShots:
    def call(
        self, *, videos: tuple[CachedVideo, ...], shot_durations, target_length: float, min_shot: float,
        max_shot: float, different_dates: bool, max_videos: int, used_combos, allow_shorter: bool = False,
    ) -> tuple[MashupShot, ...]:
        prior_videos = self._prior_videos(used_combos=used_combos)
        starts = self._starts(videos=videos, prior_videos=prior_videos)
        chosen = self._full_plan(
            starts=starts, videos=videos, shot_durations=shot_durations, target_length=target_length,
            min_shot=min_shot, max_shot=max_shot, different_dates=different_dates, max_videos=max_videos,
            used_combos=used_combos, prior_videos=prior_videos,
        )
        if chosen is not None:
            return chosen
        shorter = self._shorter_plan(
            starts=starts, videos=videos, shot_durations=shot_durations, target_length=target_length,
            min_shot=min_shot, max_shot=max_shot, different_dates=different_dates, max_videos=max_videos,
            used_combos=used_combos, prior_videos=prior_videos,
        )
        if allow_shorter is True and shorter is not None:
            return shorter
        if shorter is not None:
            raise NotEnoughContentError("There's not enough content for a full video")
        raise RuntimeError("Could not build a mash-up plan from the scanned videos")

    def _full_plan(
        self, *, starts, videos, shot_durations, target_length, min_shot, max_shot, different_dates,
        max_videos, used_combos, prior_videos,
    ):
        best = None
        fallback = None
        for start in starts:
            shots = self._walk(
                start=start, videos=videos, shot_durations=shot_durations, target_length=target_length,
                min_shot=min_shot, max_shot=max_shot, different_dates=different_dates, max_videos=max_videos,
                prior_videos=prior_videos, allow_partial=False,
            )
            if shots is None:
                continue
            if fallback is None:
                fallback = shots
            if self._combo_key(shots=shots) in used_combos:
                continue
            best = shots
            break
        if best is not None:
            return best
        return fallback

    def _shorter_plan(
        self, *, starts, videos, shot_durations, target_length, min_shot, max_shot, different_dates,
        max_videos, used_combos, prior_videos,
    ):
        best = None
        for start in starts:
            shots = self._walk(
                start=start, videos=videos, shot_durations=shot_durations, target_length=target_length,
                min_shot=min_shot, max_shot=max_shot, different_dates=different_dates, max_videos=max_videos,
                prior_videos=prior_videos, allow_partial=True,
            )
            if shots is None:
                continue
            if self._is_full(shots=shots, shot_durations=shot_durations, target_length=target_length) is True:
                continue
            if best is None or self._better(shots=shots, best=best, used_combos=used_combos) is True:
                best = shots
        return best

    def _better(self, *, shots, best, used_combos) -> bool:
        length = self._length(shots=shots)
        best_length = self._length(shots=best)
        if length > best_length + 0.0005:
            return True
        if best_length > length + 0.0005:
            return False
        shots_used = self._combo_key(shots=shots) in used_combos
        best_used = self._combo_key(shots=best) in used_combos
        if shots_used is False and best_used is True:
            return True
        return False

    def _walk(
        self, *, start, videos, shot_durations, target_length, min_shot, max_shot, different_dates,
        max_videos, prior_videos, allow_partial: bool,
    ):
        walker = WalkVarietyShots()
        return walker.call(
            start=start, videos=videos, shot_durations=shot_durations, target_length=target_length,
            min_shot=min_shot, max_shot=max_shot, different_dates=different_dates, max_videos=max_videos,
            prior_videos=prior_videos, allow_partial=allow_partial,
        )

    def _is_full(self, *, shots, shot_durations, target_length: float) -> bool:
        if shot_durations is not None:
            return len(shots) == len(shot_durations)
        return self._length(shots=shots) + 0.0005 >= target_length

    def _length(self, *, shots) -> float:
        total = 0.0
        for shot in shots:
            total = total + shot.duration_seconds
        return total

    def _prior_videos(self, *, used_combos) -> set[str]:
        prior_videos: set[str] = set()
        for combo in used_combos:
            for path in json.loads(combo):
                prior_videos.add(path)
        return prior_videos

    def _starts(self, *, videos, prior_videos):
        ordered = sorted(videos, key=self._path_key)
        fresh, used = [], []
        for video in ordered:
            if video.path in prior_videos:
                used.append(video)
            else:
                fresh.append(video)
        return tuple(fresh + used)

    def _combo_key(self, *, shots) -> str:
        return json.dumps(sorted({shot.video_path for shot in shots}))

    def _path_key(self, video: CachedVideo) -> str:
        return video.path
