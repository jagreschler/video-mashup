from dataclasses import dataclass

from video_mashup.value_objects.match_cut import MatchCut


@dataclass(frozen=True)
class CandidatePair:
    path_a: str
    path_b: str
    cuts: tuple[MatchCut, ...]
    best_distance: int
    average_distance: float
