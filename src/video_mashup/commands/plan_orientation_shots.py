import json

from video_mashup.factories.shot_strategy_factory import ShotStrategyFactory
from video_mashup.queries.find_orientation_videos import FindOrientationVideos


class PlanOrientationShots:
    def call(
        self, *, chosen, frames, embeddings, pairs, used_combos, cache, target_length: float, min_shot: float,
        max_shot: float, max_distance: int, different_dates: bool, refine: bool, min_similarity: float,
        same_name: bool, max_videos: int, shot_durations, strategy: str, orientation: str | None,
        min_visual_score: float = 0.55, pair_counts=None, opening_counts=None,
    ):
        finder = FindOrientationVideos()
        groups = finder.call(videos=chosen, orientation=orientation)
        last_error = None
        fallback = None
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
                    pair_counts=pair_counts, opening_counts=opening_counts,
                )
            except (RuntimeError, ValueError) as error:
                last_error = error
                continue
            if fallback is None:
                fallback = shots
            if shot_durations is not None:
                return shots
            if self._combo_key(shots=shots) not in used_combos:
                return shots
        if fallback is not None:
            return fallback
        if last_error is not None:
            raise last_error
        raise RuntimeError("Could not build a mash-up plan from the scanned videos")

    def _group_shots(
        self, *, videos, frames, embeddings, pairs, used_combos, cache, target_length, min_shot, max_shot,
        max_distance, different_dates, refine, min_similarity, same_name, max_videos, shot_durations, strategy,
        min_visual_score, pair_counts, opening_counts,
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
        group_pairs = self._pairs_for(pairs=pairs, paths=paths)
        factory = ShotStrategyFactory()
        chosen_strategy = factory.call(
            videos=videos, frames=tuple(group_frames), embeddings=group_embeddings, shot_durations=shot_durations,
            target_length=target_length, min_shot=min_shot, max_shot=max_shot, max_distance=max_distance,
            different_dates=different_dates, refine=refine, min_similarity=min_similarity, same_name=same_name,
            max_videos=max_videos, used_combos=used_combos, cache=cache, refined_cuts=cache.load_all(),
            pairs=group_pairs, strategy=strategy, min_visual_score=min_visual_score,
            pair_counts=pair_counts, opening_counts=opening_counts,
        )
        return chosen_strategy.call()

    def _pairs_for(self, *, pairs, paths):
        if pairs is None:
            return None
        kept = []
        for pair in pairs:
            if pair.path_a in paths and pair.path_b in paths:
                kept.append(pair)
        return tuple(kept)

    def _combo_key(self, *, shots) -> str:
        paths = []
        for shot in shots:
            paths.append(shot.video_path)
        unique = sorted(set(paths))
        return json.dumps(unique)
