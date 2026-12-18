from dataclasses import dataclass


@dataclass(frozen=True)
class VideoMetadata:
    path: str
    width: int
    height: int
    fps: float
    duration_seconds: float
