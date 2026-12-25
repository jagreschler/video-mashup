from video_mashup.strategies.embedding_match_strategy import EmbeddingMatchStrategy
from video_mashup.strategies.hash_match_strategy import HashMatchStrategy
from video_mashup.strategies.song_match_strategy import SongMatchStrategy
from video_mashup.strategies.variety_strategy import VarietyStrategy


class ShotStrategyFactory:
    def call(
        self, *, videos, frames, embeddings, shot_durations, target_length: float, min_shot: float, max_shot: float,
        max_distance: int, different_dates: bool, refine: bool, min_similarity: float, same_name: bool,
        max_videos: int, used_combos, cache, refined_cuts, pairs, strategy: str = "smooth",
        min_visual_score: float = 0.55, pair_uses=None, allow_shorter: bool = False,
    ):
        if strategy == "variety":
            return VarietyStrategy(
                videos=videos, shot_durations=shot_durations, target_length=target_length, min_shot=min_shot,
                max_shot=max_shot, different_dates=different_dates, max_videos=max_videos, used_combos=used_combos,
                allow_shorter=allow_shorter,
            )
        if strategy != "smooth":
            raise ValueError(f"Unknown strategy: {strategy}")
        if shot_durations is not None:
            return SongMatchStrategy(
                videos=videos, frames=frames, durations=shot_durations, max_distance=max_distance,
                max_videos=max_videos, used_combos=used_combos, refine=refine, min_similarity=min_similarity,
                embeddings=embeddings, different_dates=different_dates, same_name=same_name, cache=cache,
                refined_cuts=refined_cuts, pair_uses=pair_uses,
            )
        embedded = []
        embedded_map = {}
        for video in videos:
            frames_for_video = embeddings.get(video.id, ())
            if len(frames_for_video) == 0:
                continue
            embedded.append(video)
            embedded_map[video.id] = frames_for_video
        if len(embedded) >= 2:
            return EmbeddingMatchStrategy(
                videos=tuple(embedded), embeddings=embedded_map, target_length=target_length, min_shot=min_shot,
                max_shot=max_shot, min_similarity=min_similarity, different_dates=different_dates, same_name=same_name,
                max_videos=max_videos, used_combos=used_combos, refine=refine, cache=cache, refined_cuts=refined_cuts,
                pairs=pairs, min_visual_score=min_visual_score,
            )
        return HashMatchStrategy(
            videos=videos, frames=frames, target_length=target_length, min_shot=min_shot, max_shot=max_shot,
            max_distance=max_distance, different_dates=different_dates, refine=refine, min_similarity=min_similarity,
            same_name=same_name, max_videos=max_videos, used_combos=used_combos,
        )
