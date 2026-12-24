from dataclasses import dataclass


@dataclass(frozen=True)
class FramePair:
    path_a: str
    time_a: float
    path_b: str
    time_b: float
