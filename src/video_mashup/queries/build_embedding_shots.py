import json

from video_mashup.queries.find_embedding_cuts import FindEmbeddingCuts
from video_mashup.queries.find_embedding_openings import FindEmbeddingOpenings
from video_mashup.queries.refine_shot_sequence import RefineShotSequence
from video_mashup.queries.walk_embedding_shots import WalkEmbeddingShots
from video_mashup.value_objects.mashup_shot import MashupShot

_HIGH_SEAMLESS_SCORE = 0.85
_MAX_FULL_UNUSED_PLANS = 5


class BuildEmbeddingShots:
    def call(
        self, *, videos, embeddings, target_length: float, min_shot: float, max_shot: float, min_similarity: float,
        different_dates: bool = False, same_name: bool = False, max_videos: int = 8, used_combos: tuple[str, ...] = (),
        refine: bool = True, cache=None, refined_cuts=None, pairs=None, min_visual_score: float = 0.55,
        on_progress=None,
    ) -> tuple[MashupShot, ...]:
        if pairs is None:
            finder = FindEmbeddingCuts()
            pairs = finder.call(
                videos=videos, embeddings=embeddings, min_similarity=min_similarity,
                different_dates=different_dates, same_name=same_name, refined_cuts=refined_cuts,
            )
        by_path = {}
        for video in videos:
            by_path[video.path] = video
        opener = FindEmbeddingOpenings()
        starts = opener.call(
            videos=videos, pairs=pairs, min_shot=min_shot, by_path=by_path, used_count=len(used_combos),
        )
        best, best_key, fallback, fallback_key = None, None, None, None
        walker = WalkEmbeddingShots()
        total = len(starts)
        index = 0
        unused_full_plans = 0
        for current, current_in in starts:
            index = index + 1
            if on_progress is not None:
                label = f"Planning shots ({index}/{total})..."
                on_progress(index, total, label)
            shots, min_score, avg_similarity = walker.call(
                current=current, current_in=current_in, pairs=pairs, by_path=by_path, target_length=target_length,
                min_shot=min_shot, max_shot=max_shot, max_videos=max_videos, refine=refine, cache=cache,
                min_visual_score=min_visual_score,
            )
            key = self._key(
                shots=shots, target_length=target_length, min_similarity=min_score, avg_similarity=avg_similarity,
            )
            if fallback is None or key > fallback_key:
                fallback, fallback_key = shots, key
            if self._combo_key(shots=shots) in used_combos:
                continue
            if best is None or key > best_key:
                best, best_key = shots, key
            if best_key[0] + 0.0005 >= target_length:
                if min_score >= _HIGH_SEAMLESS_SCORE:
                    break
                unused_full_plans = unused_full_plans + 1
                if unused_full_plans >= _MAX_FULL_UNUSED_PLANS:
                    break
        chosen = best if best is not None else fallback
        if chosen is None or len(chosen) == 0:
            raise RuntimeError("Could not build a mash-up plan from the scanned videos")
        if refine is False:
            return chosen
        refiner = RefineShotSequence()
        return refiner.call(
            shots=chosen, videos=videos, min_shot=min_shot, max_shot=max_shot,
            target_length=target_length, cache=cache, on_progress=on_progress,
        )

    def _combo_key(self, *, shots):
        paths = set()
        for shot in shots:
            paths.add(shot.video_path)
        return json.dumps(sorted(paths))

    def _key(self, *, shots, target_length: float, min_similarity: float, avg_similarity: float):
        total = 0.0
        paths = set()
        for shot in shots:
            total = total + shot.duration_seconds
            paths.add(shot.video_path)
        capped = total if total <= target_length else target_length
        return (capped, min_similarity, avg_similarity, len(paths))
