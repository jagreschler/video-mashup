from video_mashup.queries.build_variety_shots import BuildVarietyShots
from video_mashup.value_objects.mashup_shot import MashupShot


class VarietyStrategy:
    def __init__(
        self, *, videos, shot_durations, target_length: float, min_shot: float, max_shot: float,
        different_dates: bool, max_videos: int, used_combos, allow_shorter: bool = False,
    ) -> None:
        self._videos = videos
        self._shot_durations = shot_durations
        self._target_length = target_length
        self._min_shot = min_shot
        self._max_shot = max_shot
        self._different_dates = different_dates
        self._max_videos = max_videos
        self._used_combos = used_combos
        self._allow_shorter = allow_shorter

    def call(self) -> tuple[MashupShot, ...]:
        builder = BuildVarietyShots()
        return builder.call(
            videos=self._videos, shot_durations=self._shot_durations, target_length=self._target_length,
            min_shot=self._min_shot, max_shot=self._max_shot, different_dates=self._different_dates,
            max_videos=self._max_videos, used_combos=self._used_combos, allow_shorter=self._allow_shorter,
        )
