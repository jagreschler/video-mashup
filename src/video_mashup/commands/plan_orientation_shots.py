import json

from video_mashup.errors.not_enough_content_error import NotEnoughContentError
from video_mashup.factories.shot_strategy_factory import ShotStrategyFactory
from video_mashup.queries.find_orientation_videos import FindOrientationVideos
from video_mashup.queries.find_video_date import FindVideoDate
from video_mashup.queries.keeps_dates_apart import KeepsDatesApart


class PlanOrientationShots:
    def call(
        self, *, chosen, frames, embeddings, pairs, used_combos, cache, target_length: float, min_shot: float,
        max_shot: float, max_distance: int, different_dates: bool, refine: bool, min_similarity: float,
        same_name: bool, max_videos: int, shot_durations, strategy: str, orientation: str | None,
        min_visual_score: float = 0.55, pair_uses=None, allow_shorter: bool = False,
    ):
        finder = FindOrientationVideos()
        groups = finder.call(videos=chosen, orientation=orientation)
        last_error = None
        content_error = None
        fallback = None
        shorter = None
        for group_videos in groups:
            if len(group_videos) < 2 and len(chosen) >= 2:
                continue
            try:
                shots = self._group_shots(
                    videos=group_videos, frames=frames, embeddings=embeddings, pairs=pairs,
                    used_combos=used_combos, cache=cache, target_length=target_length, min_shot=min_shot,
                    max_shot=max_shot, max_distance=max_distance, different_dates=different_dates,
                    refine=refine, min_similarity=min_similarity, same_name=same_name, max_videos=max_videos,
                    shot_durations=shot_durations, strategy=strategy, min_visual_score=min_visual_score,
                    pair_uses=pair_uses, allow_shorter=allow_shorter,
                )
            except (RuntimeError, ValueError) as error:
                last_error = error
                if isinstance(error, NotEnoughContentError) is True:
                    content_error = error
                continue
            full = self._is_full(shots=shots, shot_durations=shot_durations, target_length=target_length)
            if strategy == "variety" and full is False:
                shorter = self._longer(current=shorter, candidate=shots)
                continue
            if fallback is None:
                fallback = shots
            if self._combo_key(shots=shots) not in used_combos:
                return shots
        if fallback is not None:
            return fallback
        if shorter is not None:
            return shorter
        if content_error is not None:
            raise content_error
        if last_error is not None:
            raise last_error
        raise RuntimeError("Could not build a mash-up plan from the scanned videos")

    def _group_shots(
        self, *, videos, frames, embeddings, pairs, used_combos, cache, target_length, min_shot, max_shot,
        max_distance, different_dates, refine, min_similarity, same_name, max_videos, shot_durations, strategy,
        min_visual_score, pair_uses, allow_shorter,
    ):
        ids = set()
        paths = set()
        for video in videos:
            ids.add(video.id)
            paths.add(video.path)
        group_frames = []
        for frame in frames:
            if frame.video_id in ids:
                group_frames.append(frame)
        group_embeddings = {}
        for video_id, rows in embeddings.items():
            if video_id in ids:
                group_embeddings[video_id] = rows
        checker = KeepsDatesApart()
        keep_dates_apart = checker.call(videos=videos, different_dates=different_dates)
        group_pairs = self._pairs_for(pairs=pairs, paths=paths, videos=videos, different_dates=keep_dates_apart)
        factory = ShotStrategyFactory()
        chosen_strategy = factory.call(
            videos=videos, frames=tuple(group_frames), embeddings=group_embeddings, shot_durations=shot_durations,
            target_length=target_length, min_shot=min_shot, max_shot=max_shot, max_distance=max_distance,
            different_dates=keep_dates_apart, refine=refine, min_similarity=min_similarity, same_name=same_name,
            max_videos=max_videos, used_combos=used_combos, cache=cache, refined_cuts=cache.load_all(),
            pairs=group_pairs, strategy=strategy, min_visual_score=min_visual_score, pair_uses=pair_uses,
            allow_shorter=allow_shorter,
        )
        return chosen_strategy.call()

    def _pairs_for(self, *, pairs, paths, videos, different_dates: bool):
        if pairs is None:
            return None
        dates = {}
        if different_dates is True:
            finder = FindVideoDate()
            for video in videos:
                dates[video.path] = finder.call(path=video.path, mtime_ns=video.mtime_ns)
        kept = []
        for pair in pairs:
            if pair.path_a not in paths or pair.path_b not in paths:
                continue
            if different_dates is True and dates[pair.path_a] == dates[pair.path_b]:
                continue
            kept.append(pair)
        return tuple(kept)

    def _is_full(self, *, shots, shot_durations, target_length: float) -> bool:
        if shot_durations is not None:
            return len(shots) == len(shot_durations)
        total = 0.0
        for shot in shots:
            total = total + shot.duration_seconds
        return total + 0.0005 >= target_length

    def _longer(self, *, current, candidate):
        if current is None:
            return candidate
        current_length = 0.0
        candidate_length = 0.0
        for shot in current:
            current_length = current_length + shot.duration_seconds
        for shot in candidate:
            candidate_length = candidate_length + shot.duration_seconds
        if candidate_length > current_length + 0.0005:
            return candidate
        return current

    def _combo_key(self, *, shots) -> str:
        paths = []
        for shot in shots:
            paths.append(shot.video_path)
        unique = sorted(set(paths))
        return json.dumps(unique)
