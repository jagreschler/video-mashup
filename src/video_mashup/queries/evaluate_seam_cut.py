from pathlib import Path

from video_mashup.commands.refine_match_cut import RefineMatchCut
from video_mashup.value_objects.planned_cut import PlannedCut
from video_mashup.value_objects.refined_cut import RefinedCut

_MAX_CANDIDATES = 3
_HIGH_VISUAL_SCORE = 0.85


class EvaluateSeamCut:
    def call(
        self, *, candidates, current, current_in: float, min_shot: float, max_shot: float,
        remaining: float, refine: bool, cache, min_visual_score: float, min_in_by_path, last_used,
    ):
        if len(candidates) == 0:
            return None
        if refine is False or Path(current.path).is_file() is False:
            return self._best_embedding(candidates=candidates, last_used=last_used)
        ranked = sorted(candidates, key=self._embedding_key, reverse=True)
        best = None
        for embedding, planned in ranked[:_MAX_CANDIDATES]:
            visual_score = None
            if Path(planned.video_b.path).is_file() is False:
                scored = (embedding, planned)
            else:
                refined = self._visual(
                    current=current, planned=planned, current_in=current_in, min_shot=min_shot,
                    max_shot=max_shot, remaining=remaining, cache=cache,
                    min_in=min_in_by_path.get(planned.video_b.path, 0.0),
                )
                if refined is None or refined[2] < min_visual_score:
                    continue
                chosen = PlannedCut(
                    video_b=planned.video_b, from_seconds=refined[0], to_seconds=refined[1],
                    distance=planned.distance, type=planned.type,
                )
                visual_score = refined[2]
                scored = (0.5 * embedding + 0.5 * visual_score, chosen)
            if best is None or scored[0] > best[0]:
                best = scored
            if visual_score is not None and visual_score >= _HIGH_VISUAL_SCORE:
                break
        if best is None:
            return None
        return best[1], best[0]

    def _best_embedding(self, *, candidates, last_used):
        best = None
        for embedding, planned in candidates:
            used = last_used.get(planned.video_b.path, -1)
            candidate = (-embedding, used, planned.video_b.path, planned.from_seconds, planned.to_seconds, planned)
            if best is None or candidate[:5] < best[:5]:
                best = candidate
        return best[5], -best[0]

    def _embedding_key(self, item) -> float:
        return item[0]

    def _visual(self, *, current, planned, current_in, min_shot, max_shot, remaining, cache, min_in):
        if cache is not None:
            cached = cache.find(
                path_a=current.path, path_b=planned.video_b.path,
                coarse_out=planned.from_seconds, coarse_in=planned.to_seconds,
            )
            if cached is not None:
                fitted = self._fits(
                    current=current, planned=planned, current_in=current_in, min_shot=min_shot, max_shot=max_shot,
                    remaining=remaining, min_in=min_in, from_seconds=cached.refined_out, to_seconds=cached.refined_in,
                )
                if fitted is True:
                    return cached.refined_out, cached.refined_in, cached.similarity
        refined = RefineMatchCut().call(
            path_a=current.path, path_b=planned.video_b.path, out_seconds=planned.from_seconds,
            in_seconds=planned.to_seconds, duration_a=current.duration, duration_b=planned.video_b.duration,
            current_in=current_in, min_shot=min_shot, max_shot=max_shot, remaining=remaining, min_in=min_in,
        )
        if refined is None:
            return None
        if self._fits(
            current=current, planned=planned, current_in=current_in, min_shot=min_shot, max_shot=max_shot,
            remaining=remaining, min_in=min_in, from_seconds=refined[0], to_seconds=refined[1],
        ) is False:
            return None
        if cache is not None:
            cache.save(cut=RefinedCut(
                path_a=current.path, path_b=planned.video_b.path, coarse_out=planned.from_seconds,
                coarse_in=planned.to_seconds, refined_out=refined[0], refined_in=refined[1], similarity=refined[2],
            ))
        return refined

    def _fits(
        self, *, current, planned, current_in, min_shot, max_shot, remaining, min_in, from_seconds, to_seconds,
    ) -> bool:
        window_start = current_in + min_shot
        window_end = min(current.duration, current_in + max_shot)
        if from_seconds + 0.0005 < window_start or from_seconds - 0.0005 > window_end:
            return False
        if to_seconds + 0.0005 < min_in:
            return False
        leftover = planned.video_b.duration - to_seconds
        remaining_after = remaining - (from_seconds - current_in)
        needed = min_shot if remaining_after >= min_shot else max(remaining_after, 0.0)
        return leftover + 0.0005 >= needed
