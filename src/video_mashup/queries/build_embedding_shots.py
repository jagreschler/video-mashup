from video_mashup.queries.find_embedding_cuts import FindEmbeddingCuts
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.match_cut import MatchCut
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.planned_cut import PlannedCut
from video_mashup.value_objects.shot_transition import ShotTransition


class BuildEmbeddingShots:
    def call(
        self, *, videos, embeddings, target_length: float, min_shot: float,
        max_shot: float, min_similarity: float, different_dates: bool = False, same_name: bool = False,
    ) -> tuple[MashupShot, ...]:
        finder = FindEmbeddingCuts()
        pairs = finder.call(
            videos=videos, embeddings=embeddings,
            min_similarity=min_similarity, different_dates=different_dates, same_name=same_name,
        )
        by_path = {}
        for video in videos:
            by_path[video.path] = video
        current, current_in = self._opening(videos=videos, pairs=pairs, min_shot=min_shot)
        shots: list[MashupShot] = []
        last_used: dict[str, int] = {}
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
                current=current, current_in=current_in, pairs=pairs, by_path=by_path,
                min_shot=min_shot, max_shot=max_shot, remaining=remaining, last_used=last_used,
            )
            if cut is None:
                duration = min(available, max_shot, remaining)
                if duration <= 0:
                    break
                shots.append(self._shot(len(shots) + 1, current, current_in, duration, None))
                break
            shots.append(self._cut_shot(len(shots) + 1, current, current_in, cut))
            cumulative = cumulative + (cut.from_seconds - current_in)
            last_used[current.path] = step
            step = step + 1
            current = cut.video_b
            current_in = cut.to_seconds
        if len(shots) == 0:
            raise RuntimeError("Could not build a mash-up plan from the scanned videos")
        return tuple(shots)

    def _opening(self, *, videos, pairs, min_shot: float):
        best = None
        for pair in pairs:
            for cut in pair.cuts:
                score = cut.similarity
                if score is None:
                    continue
                candidate = (-score, cut.path_a, cut.time_a, cut.path_b, cut.time_b)
                if best is None or candidate < best:
                    best = candidate
        if best is None:
            ordered = sorted(videos, key=self._path_key)
            return ordered[0], 0.0
        video = None
        for item in videos:
            if item.path == best[1]:
                video = item
        if video is None:
            return videos[0], 0.0
        cut_time = best[2]
        if cut_time < min_shot:
            return video, 0.0
        start = cut_time - min_shot
        if start < 0:
            start = 0.0
        return video, start

    def _path_key(self, video: CachedVideo) -> str:
        return video.path

    def _next_cut(self, *, current, current_in, pairs, by_path, min_shot, max_shot, remaining, last_used):
        window_start = current_in + min_shot
        window_end = current_in + max_shot
        if current.duration < window_end:
            window_end = current.duration
        best = None
        for pair in pairs:
            for cut in pair.cuts:
                planned = self._planned(current=current, cut=cut, by_path=by_path)
                if planned is None:
                    continue
                if planned.from_seconds + 0.0005 < window_start or planned.from_seconds - 0.0005 > window_end:
                    continue
                leftover = planned.video_b.duration - planned.to_seconds
                needed = min_shot
                remaining_after = remaining - (planned.from_seconds - current_in)
                if remaining_after < min_shot:
                    needed = remaining_after
                if needed < 0:
                    needed = 0.0
                if leftover + 0.0005 < needed:
                    continue
                score = cut.similarity
                if score is None:
                    score = 0.0
                used = last_used.get(planned.video_b.path, -1)
                candidate = (-score, used, planned.video_b.path, planned.from_seconds, planned.to_seconds, planned)
                if best is None or candidate[:5] < best[:5]:
                    best = candidate
        if best is None:
            return None
        return best[5]

    def _planned(self, *, current: CachedVideo, cut: MatchCut, by_path) -> PlannedCut | None:
        if cut.path_a == current.path:
            video_b = by_path.get(cut.path_b)
            from_seconds = cut.time_a
            to_seconds = cut.time_b
        elif cut.path_b == current.path:
            video_b = by_path.get(cut.path_a)
            from_seconds = cut.time_b
            to_seconds = cut.time_a
        else:
            return None
        if video_b is None:
            return None
        return PlannedCut(video_b=video_b, from_seconds=from_seconds, to_seconds=to_seconds, distance=0, type="match")

    def _cut_shot(self, index: int, video: CachedVideo, current_in: float, cut: PlannedCut) -> MashupShot:
        transition = ShotTransition(type=cut.type, distance=cut.distance, from_seconds=cut.from_seconds, to_seconds=cut.to_seconds)
        return self._shot(index, video, current_in, cut.from_seconds - current_in, transition)

    def _shot(self, index: int, video: CachedVideo, in_seconds: float, duration: float, transition: ShotTransition | None) -> MashupShot:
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
            out_seconds=round(rounded_in + rounded_duration, 3),
            duration_seconds=rounded_duration, transition_out=rounded_transition)

