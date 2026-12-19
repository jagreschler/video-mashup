import json

from video_mashup.queries.find_embedding_cuts import FindEmbeddingCuts
from video_mashup.queries.refine_shot_sequence import RefineShotSequence
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.planned_cut import PlannedCut
from video_mashup.value_objects.shot_transition import ShotTransition

class BuildEmbeddingShots:
    def call(
        self, *, videos, embeddings, target_length: float, min_shot: float, max_shot: float, min_similarity: float,
        different_dates: bool = False, same_name: bool = False, max_videos: int = 8, used_combos: tuple[str, ...] = (), refine: bool = True, cache=None, refined_cuts=None, pairs=None) -> tuple[MashupShot, ...]:
        if pairs is None:
            finder = FindEmbeddingCuts()
            pairs = finder.call(videos=videos, embeddings=embeddings, min_similarity=min_similarity, different_dates=different_dates, same_name=same_name, refined_cuts=refined_cuts)
        by_path = {video.path: video for video in videos}
        starts = self._openings(videos=videos, pairs=pairs, min_shot=min_shot, by_path=by_path, used_count=len(used_combos))
        best, best_key, fallback, fallback_key = None, None, None, None
        for current, current_in in starts:
            shots, avg_similarity = self._walk(current=current, current_in=current_in, pairs=pairs, by_path=by_path, target_length=target_length, min_shot=min_shot, max_shot=max_shot, max_videos=max_videos)
            key = self._key(shots=shots, target_length=target_length, avg_similarity=avg_similarity)
            if fallback is None or key > fallback_key:
                fallback, fallback_key = shots, key
            if self._combo_key(shots=shots) in used_combos:
                continue
            if best is None or key > best_key:
                best, best_key = shots, key
        chosen = best if best is not None else fallback
        if chosen is None or len(chosen) == 0:
            raise RuntimeError("Could not build a mash-up plan from the scanned videos")
        if refine is False:
            return chosen
        refiner = RefineShotSequence()
        return refiner.call(shots=chosen, videos=videos, min_shot=min_shot, max_shot=max_shot, target_length=target_length, cache=cache)
    def _openings(self, *, videos, pairs, min_shot: float, by_path, used_count: int):
        ranked = []
        for pair in pairs:
            for cut in pair.cuts:
                score = 0.0 if cut.similarity is None else cut.similarity
                for path, cut_time in ((cut.path_a, cut.time_a), (cut.path_b, cut.time_b)):
                    video = by_path.get(path)
                    if video is None:
                        continue
                    start = cut_time - min_shot
                    if cut_time < min_shot or start < 0:
                        start = 0.0
                    ranked.append((-score, -(video.duration - start), video.path, start, video))
        ranked.sort(key=self._opening_key)
        chosen = []
        seen = set()
        for item in ranked:
            key = (item[4].path, item[3])
            if key in seen:
                continue
            seen.add(key)
            chosen.append((item[4], item[3]))
            limit = 15 if used_count == 0 else 15 + used_count * 5
            if len(chosen) >= limit:
                break
        if len(chosen) == 0:
            return ((sorted(videos, key=lambda video: video.path)[0], 0.0),)
        return tuple(chosen)
    def _opening_key(self, item):
        return item[:4]
    def _combo_key(self, *, shots):
        paths = {shot.video_path for shot in shots}
        return json.dumps(sorted(paths))
    def _key(self, *, shots, target_length: float, avg_similarity: float):
        total = 0.0
        paths = set()
        for shot in shots:
            total = total + shot.duration_seconds
            paths.add(shot.video_path)
        capped = total if total <= target_length else target_length
        return (capped, len(paths), avg_similarity)
    def _walk(self, *, current, current_in, pairs, by_path, target_length, min_shot, max_shot, max_videos):
        shots, last_used, cursors, used = [], {}, {}, {current.path}
        cumulative, step, score_sum, cuts = 0.0, 0, 0.0, 0
        while cumulative + 0.0005 < target_length:
            remaining = target_length - cumulative
            available = current.duration - current_in
            if available <= 0:
                break
            if remaining <= max_shot and available + 0.0005 >= remaining:
                shots.append(self._shot(len(shots) + 1, current, current_in, remaining, None))
                break
            found = self._next_cut(current=current, current_in=current_in, pairs=pairs, by_path=by_path, min_shot=min_shot, max_shot=max_shot, remaining=remaining, last_used=last_used, used_videos=used, max_videos=max_videos, cursors=cursors)
            if found is None:
                duration = min(available, max_shot, remaining)
                if duration <= 0:
                    break
                shots.append(self._shot(len(shots) + 1, current, current_in, duration, None))
                break
            cut, score = found
            score_sum = score_sum + score
            cuts = cuts + 1
            transition = ShotTransition(type=cut.type, distance=cut.distance, from_seconds=cut.from_seconds, to_seconds=cut.to_seconds)
            shots.append(self._shot(len(shots) + 1, current, current_in, cut.from_seconds - current_in, transition))
            cursors[current.path] = shots[-1].out_seconds
            cumulative = cumulative + (cut.from_seconds - current_in)
            last_used[current.path] = step
            step = step + 1
            used.add(cut.video_b.path)
            current = cut.video_b
            current_in = cut.to_seconds
        avg_similarity = 0.0 if cuts == 0 else score_sum / cuts
        return tuple(shots), avg_similarity
    def _next_cut(self, *, current, current_in, pairs, by_path, min_shot, max_shot, remaining, last_used, used_videos, max_videos, cursors):
        window_start = current_in + min_shot
        window_end = min(current.duration, current_in + max_shot)
        best = None
        capped = len(used_videos) >= max_videos
        for pair in pairs:
            for cut in pair.cuts:
                planned = self._planned(current=current, cut=cut, by_path=by_path)
                if planned is None:
                    continue
                if capped is True and planned.video_b.path not in used_videos:
                    continue
                if planned.from_seconds + 0.0005 < window_start or planned.from_seconds - 0.0005 > window_end or planned.to_seconds + 0.0005 < cursors.get(planned.video_b.path, 0.0):
                    continue
                leftover = planned.video_b.duration - planned.to_seconds
                remaining_after = remaining - (planned.from_seconds - current_in)
                needed = min_shot if remaining_after >= min_shot else max(remaining_after, 0.0)
                if leftover + 0.0005 < needed:
                    continue
                score = 0.0 if cut.similarity is None else cut.similarity
                used = last_used.get(planned.video_b.path, -1)
                candidate = (-score, used, planned.video_b.path, planned.from_seconds, planned.to_seconds, planned)
                if best is None or candidate[:5] < best[:5]:
                    best = candidate
        if best is None:
            return None
        return best[5], -best[0]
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
        rounded_in, rounded_duration, rounded_transition = round(in_seconds, 3), round(duration, 3), transition
        if transition is not None:
            rounded_transition = ShotTransition(type=transition.type, distance=transition.distance, from_seconds=round(transition.from_seconds, 3), to_seconds=round(transition.to_seconds, 3))
        return MashupShot(index=index, video_path=video.path, in_seconds=rounded_in, out_seconds=round(rounded_in + rounded_duration, 3), duration_seconds=rounded_duration, transition_out=rounded_transition)
