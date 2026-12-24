from dataclasses import dataclass


@dataclass(frozen=True)
class SongSearchSettings:
    videos: tuple
    grouped: dict
    durations: tuple[float, ...]
    max_distance: int
    max_videos: int
    embeddings: dict
    embedding_index: dict
    different_dates: bool
    same_name: bool
    min_similarity: float
    pairs: tuple | None
    refined_cuts: dict | None
    pair_counts: dict
