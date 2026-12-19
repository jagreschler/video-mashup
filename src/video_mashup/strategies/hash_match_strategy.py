from video_mashup.queries.build_mashup_shots import BuildMashupShots
from video_mashup.value_objects.mashup_shot import MashupShot


class HashMatchStrategy:
    def __init__(
        self, *, videos, frames, target_length: float, min_shot: float, max_shot: float, max_distance: int,
        different_dates: bool, refine: bool, min_similarity: float, same_name: bool, max_videos: int, used_combos,
    ) -> None:
        self._videos = videos
        self._frames = frames
        self._target_length = target_length
        self._min_shot = min_shot
        self._max_shot = max_shot
        self._max_distance = max_distance
        self._different_dates = different_dates
        self._refine = refine
        self._min_similarity = min_similarity
        self._same_name = same_name
        self._max_videos = max_videos
        self._used_combos = used_combos

    def call(self) -> tuple[MashupShot, ...]:
        builder = BuildMashupShots()
        return builder.call(
            videos=self._videos, frames=self._frames, target_length=self._target_length, min_shot=self._min_shot,
            max_shot=self._max_shot, max_distance=self._max_distance, different_dates=self._different_dates,
            refine=self._refine, min_similarity=self._min_similarity, same_name=self._same_name,
            max_videos=self._max_videos, used_combos=self._used_combos,
        )
