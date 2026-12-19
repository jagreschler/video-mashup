from dataclasses import dataclass


@dataclass(frozen=True)
class RefinedCut:
    path_a: str
    path_b: str
    coarse_out: float
    coarse_in: float
    refined_out: float
    refined_in: float
    similarity: float
