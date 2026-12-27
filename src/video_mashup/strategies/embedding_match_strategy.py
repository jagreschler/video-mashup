from video_mashup.queries.build_embedding_shots import BuildEmbeddingShots
from video_mashup.value_objects.mashup_shot import MashupShot


class EmbeddingMatchStrategy:
    def __init__(
        self, *, videos, embeddings, target_length: float, min_shot: float, max_shot: float, min_similarity: float,
        different_dates: bool, same_name: bool, max_videos: int, used_combos, refine: bool, cache, refined_cuts, pairs,
        min_visual_score: float = 0.55, on_progress=None,
    ) -> None:
        self._videos = videos
        self._embeddings = embeddings
        self._target_length = target_length
        self._min_shot = min_shot
        self._max_shot = max_shot
        self._min_similarity = min_similarity
        self._different_dates = different_dates
        self._same_name = same_name
        self._max_videos = max_videos
        self._used_combos = used_combos
        self._refine = refine
        self._cache = cache
        self._refined_cuts = refined_cuts
        self._pairs = pairs
        self._min_visual_score = min_visual_score
        self._on_progress = on_progress

    def call(self) -> tuple[MashupShot, ...]:
        builder = BuildEmbeddingShots()
        return builder.call(
            videos=self._videos, embeddings=self._embeddings, target_length=self._target_length,
            min_shot=self._min_shot, max_shot=self._max_shot, min_similarity=self._min_similarity,
            different_dates=self._different_dates, same_name=self._same_name, max_videos=self._max_videos,
            used_combos=self._used_combos, refine=self._refine, cache=self._cache, refined_cuts=self._refined_cuts,
            pairs=self._pairs, min_visual_score=self._min_visual_score, on_progress=self._on_progress,
        )
