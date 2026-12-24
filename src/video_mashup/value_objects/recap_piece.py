from dataclasses import dataclass


@dataclass(frozen=True)
class RecapPiece:
    video_path: str
    in_seconds: float
    out_seconds: float
    duration_seconds: float
    shot_index: int
    shot_duration: float
    shot_out: float
