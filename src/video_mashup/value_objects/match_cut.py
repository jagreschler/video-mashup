from dataclasses import dataclass


@dataclass(frozen=True)
class MatchCut:
    path_a: str
    path_b: str
    time_a: float
    time_b: float
    distance: int
    similarity: float | None = None
