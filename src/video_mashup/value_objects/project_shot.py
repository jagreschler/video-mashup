from dataclasses import dataclass


@dataclass(frozen=True)
class ProjectShot:
    video_path: str
    in_seconds: float
    out_seconds: float
    duration_seconds: float
    recap: bool = False
