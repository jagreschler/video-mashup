from dataclasses import dataclass
from dataclasses import field


@dataclass(frozen=True)
class SongSearchSettings:
    videos: tuple
    grouped: dict
    durations: tuple[float, ...]
    max_distance: int
    max_videos: int
    embedding_index: dict
    different_dates: bool
    same_name: bool
    min_similarity: float
    refined_cuts: dict | None
    pair_uses: dict = field(default_factory=dict)
    clear_starts: bool = False
