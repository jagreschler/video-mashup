from video_mashup.queries.evaluate_seam_cut import EvaluateSeamCut
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.planned_cut import PlannedCut
from video_mashup.value_objects.shot_transition import ShotTransition


class WalkEmbeddingShots:
    def call(
        self, *, current, current_in, pairs, by_path, target_length, min_shot, max_shot, max_videos,
        refine, cache, min_visual_score,
    ):
        shots, last_used, cursors, used = [], {}, {}, {current.path}
        cumulative, step, score_sum, cuts, min_score = 0.0, 0, 0.0, 0, None
        while cumulative + 0.0005 < target_length:
            remaining = target_length - cumulative
            available = current.duration - current_in
            if available <= 0:
                break
            if remaining <= max_shot and available + 0.0005 >= remaining:
                shots.append(self._shot(len(shots) + 1, current, current_in, remaining, None))
                break
            found = self._next_cut(
                current=current, current_in=current_in, pairs=pairs, by_path=by_path, min_shot=min_shot,
                max_shot=max_shot, remaining=remaining, last_used=last_used, used_videos=used,
                max_videos=max_videos, cursors=cursors, refine=refine, cache=cache,
                min_visual_score=min_visual_score,
            )
            if found is None:
                duration = min(available, max_shot, remaining)
                if duration <= 0:
                    break
                shots.append(self._shot(len(shots) + 1, current, current_in, duration, None))
                break
            cut, score = found
            score_sum = score_sum + score
            cuts = cuts + 1
            if min_score is None or score < min_score:
                min_score = score
            transition = ShotTransition(
                type=cut.type, distance=cut.distance, from_seconds=cut.from_seconds, to_seconds=cut.to_seconds,
            )
            shots.append(self._shot(len(shots) + 1, current, current_in, cut.from_seconds - current_in, transition))
            cursors[current.path] = shots[-1].out_seconds
            cumulative = cumulative + (cut.from_seconds - current_in)
            last_used[current.path] = step
            step = step + 1
            used.add(cut.video_b.path)
            current = cut.video_b
            current_in = cut.to_seconds
        avg_similarity = 0.0 if cuts == 0 else score_sum / cuts
        weakest = 0.0 if min_score is None else min_score
        return tuple(shots), weakest, avg_similarity

    def _next_cut(
        self, *, current, current_in, pairs, by_path, min_shot, max_shot, remaining, last_used,
        used_videos, max_videos, cursors, refine, cache, min_visual_score,
    ):
        window_start = current_in + min_shot
        window_end = min(current.duration, current_in + max_shot)
        capped = len(used_videos) >= max_videos
        candidates = []
        for pair in pairs:
            for cut in pair.cuts:
                planned = self._planned(current=current, cut=cut, by_path=by_path)
                if planned is None:
                    continue
                if capped is True and planned.video_b.path not in used_videos:
                    continue
                if planned.from_seconds + 0.0005 < window_start or planned.from_seconds - 0.0005 > window_end:
                    continue
                if planned.to_seconds + 0.0005 < cursors.get(planned.video_b.path, 0.0):
                    continue
                leftover = planned.video_b.duration - planned.to_seconds
                remaining_after = remaining - (planned.from_seconds - current_in)
                needed = min_shot if remaining_after >= min_shot else max(remaining_after, 0.0)
                if leftover + 0.0005 < needed:
                    continue
                score = 0.0 if cut.similarity is None else cut.similarity
                candidates.append((score, planned))
        evaluator = EvaluateSeamCut()
        return evaluator.call(
            candidates=tuple(candidates), current=current, current_in=current_in, min_shot=min_shot,
            max_shot=max_shot, remaining=remaining, refine=refine, cache=cache,
            min_visual_score=min_visual_score, min_in_by_path=cursors, last_used=last_used,
        )

    def _planned(self, *, current, cut, by_path) -> PlannedCut | None:
        if cut.path_a == current.path:
            video_b, from_seconds, to_seconds = by_path.get(cut.path_b), cut.time_a, cut.time_b
        elif cut.path_b == current.path:
            video_b, from_seconds, to_seconds = by_path.get(cut.path_a), cut.time_b, cut.time_a
        else:
            return None
        if video_b is None:
            return None
        return PlannedCut(video_b=video_b, from_seconds=from_seconds, to_seconds=to_seconds, distance=0, type="match")

    def _shot(self, index: int, video, in_seconds: float, duration: float, transition: ShotTransition | None) -> MashupShot:
        rounded_in = round(in_seconds, 3)
        rounded_duration = round(duration, 3)
        rounded_transition = transition
        if transition is not None:
            rounded_transition = ShotTransition(
                type=transition.type, distance=transition.distance,
                from_seconds=round(transition.from_seconds, 3), to_seconds=round(transition.to_seconds, 3),
            )
        return MashupShot(
            index=index, video_path=video.path, in_seconds=rounded_in,
            out_seconds=round(rounded_in + rounded_duration, 3), duration_seconds=rounded_duration,
            transition_out=rounded_transition,
        )
