from video_mashup.queries.find_embedding_cuts import FindEmbeddingCuts
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.planned_cut import PlannedCut
from video_mashup.value_objects.shot_transition import ShotTransition


class BuildEmbeddingShots:
    def call(
        self, *, videos, embeddings, target_length: float, min_shot: float, max_shot: float,
        min_similarity: float, different_dates: bool = False, same_name: bool = False,
        max_videos: int = 8) -> tuple[MashupShot, ...]:
        finder = FindEmbeddingCuts()
        pairs = finder.call(
            videos=videos, embeddings=embeddings, min_similarity=min_similarity,
            different_dates=different_dates, same_name=same_name)
        by_path = {}
        for video in videos:
            by_path[video.path] = video
        starts = self._openings(videos=videos, pairs=pairs, min_shot=min_shot, by_path=by_path)
        best = None
        best_key = None
        for current, current_in in starts:
            shots = self._walk(
                current=current, current_in=current_in, pairs=pairs, by_path=by_path,
                target_length=target_length, min_shot=min_shot, max_shot=max_shot, max_videos=max_videos)
            key = self._key(shots=shots, target_length=target_length)
            if best is None or key > best_key:
                best, best_key = shots, key
        if best is None or len(best) == 0:
            raise RuntimeError("Could not build a mash-up plan from the scanned videos")
        return best
    def _openings(self, *, videos, pairs, min_shot: float, by_path):
        ranked = []
        for pair in pairs:
            for cut in pair.cuts:
                score = 0.0 if cut.similarity is None else cut.similarity
                for path, cut_time in ((cut.path_a, cut.time_a), (cut.path_b, cut.time_b)):
                    video = by_path.get(path)
                    if video is None:
                        continue
                    start = 0.0 if cut_time < min_shot else cut_time - min_shot
                    if start < 0:
                        start = 0.0
                    ranked.append((-score, -(video.duration - start), video.path, start, video))
        ranked.sort()
        chosen = []
        seen = set()
        for item in ranked:
            key = (item[4].path, item[3])
            if key in seen:
                continue
            seen.add(key)
            chosen.append((item[4], item[3]))
            if len(chosen) >= 15:
                break
        if len(chosen) == 0:
            ordered = sorted(videos, key=lambda video: video.path)
            return ((ordered[0], 0.0),)
        return tuple(chosen)
    def _key(self, *, shots, target_length: float):
        total = 0.0
        paths = set()
        for shot in shots:
            total = total + shot.duration_seconds
            paths.add(shot.video_path)
        capped = total if total <= target_length else target_length
        return (capped, len(paths), 0.0)
    def _walk(self, *, current, current_in, pairs, by_path, target_length, min_shot, max_shot, max_videos):
        shots: list[MashupShot] = []
        last_used: dict[str, int] = {}
        used = {current.path}
        cumulative = 0.0
        step = 0
        while cumulative + 0.0005 < target_length:
            remaining = target_length - cumulative
            available = current.duration - current_in
            if available <= 0:
                break
            if remaining <= max_shot and available + 0.0005 >= remaining:
                shots.append(self._shot(len(shots) + 1, current, current_in, remaining, None))
                break
            cut = self._next_cut(
                current=current, current_in=current_in, pairs=pairs, by_path=by_path, min_shot=min_shot,
                max_shot=max_shot, remaining=remaining, last_used=last_used, used_videos=used, max_videos=max_videos)
            if cut is None:
                duration = min(available, max_shot, remaining)
                if duration <= 0:
                    break
                shots.append(self._shot(len(shots) + 1, current, current_in, duration, None))
                break
            transition = ShotTransition(type=cut.type, distance=cut.distance, from_seconds=cut.from_seconds, to_seconds=cut.to_seconds)
            shots.append(self._shot(len(shots) + 1, current, current_in, cut.from_seconds - current_in, transition))
            cumulative = cumulative + (cut.from_seconds - current_in)
            last_used[current.path] = step
            step = step + 1
            used.add(cut.video_b.path)
            current = cut.video_b
            current_in = cut.to_seconds
        return tuple(shots)
    def _next_cut(self, *, current, current_in, pairs, by_path, min_shot, max_shot, remaining, last_used, used_videos, max_videos):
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
                if planned.from_seconds + 0.0005 < window_start or planned.from_seconds - 0.0005 > window_end:
                    continue
                leftover = planned.video_b.duration - planned.to_seconds
                remaining_after = remaining - (planned.from_seconds - current_in)
                needed = min_shot if remaining_after >= min_shot else remaining_after
                if needed < 0:
                    needed = 0.0
                if leftover + 0.0005 < needed:
                    continue
                score = 0.0 if cut.similarity is None else cut.similarity
                used = last_used.get(planned.video_b.path, -1)
                candidate = (-score, used, planned.video_b.path, planned.from_seconds, planned.to_seconds, planned)
                if best is None or candidate[:5] < best[:5]:
                    best = candidate
        if best is None:
            return None
        return best[5]
    def _planned(self, *, current: CachedVideo, cut, by_path) -> PlannedCut | None:
        if cut.path_a == current.path:
            video_b, from_seconds, to_seconds = by_path.get(cut.path_b), cut.time_a, cut.time_b
        elif cut.path_b == current.path:
            video_b, from_seconds, to_seconds = by_path.get(cut.path_a), cut.time_b, cut.time_a
        else:
            return None
        if video_b is None:
            return None
        return PlannedCut(video_b=video_b, from_seconds=from_seconds, to_seconds=to_seconds, distance=0, type="match")
    def _shot(self, index: int, video: CachedVideo, in_seconds: float, duration: float, transition: ShotTransition | None) -> MashupShot:
        rounded_in = round(in_seconds, 3)
        rounded_duration = round(duration, 3)
        rounded_transition = transition
        if transition is not None:
            rounded_transition = ShotTransition(
                type=transition.type, distance=transition.distance,
                from_seconds=round(transition.from_seconds, 3), to_seconds=round(transition.to_seconds, 3))
        return MashupShot(
            index=index, video_path=video.path, in_seconds=rounded_in, out_seconds=round(rounded_in + rounded_duration, 3),
            duration_seconds=rounded_duration, transition_out=rounded_transition)
