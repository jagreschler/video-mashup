from video_mashup.queries.build_song_shots import BuildSongShots
from video_mashup.value_objects.mashup_shot import MashupShot


class SongMatchStrategy:
    def __init__(
        self, *, videos, frames, durations, max_distance: int, max_videos: int, used_combos, refine: bool,
        min_similarity: float, embeddings, different_dates: bool, same_name: bool, cache, refined_cuts, pairs=None,
        used_edits=(),
    ) -> None:
        self._videos = videos
        self._frames = frames
        self._durations = durations
        self._max_distance = max_distance
        self._max_videos = max_videos
        self._used_combos = used_combos
        self._refine = refine
        self._min_similarity = min_similarity
        self._embeddings = embeddings
        self._different_dates = different_dates
        self._same_name = same_name
        self._cache = cache
        self._refined_cuts = refined_cuts
        self._pairs = pairs
        self._used_edits = used_edits

    def call(self) -> tuple[MashupShot, ...]:
        builder = BuildSongShots()
        return builder.call(
            videos=self._videos, frames=self._frames, durations=self._durations, max_distance=self._max_distance,
            max_videos=self._max_videos, used_combos=self._used_combos, refine=self._refine,
            min_similarity=self._min_similarity, embeddings=self._embeddings, different_dates=self._different_dates,
            same_name=self._same_name, cache=self._cache, refined_cuts=self._refined_cuts, pairs=self._pairs,
            used_edits=self._used_edits,
        )
