from dataclasses import dataclass


@dataclass(frozen=True)
class PreviewClip:
    index: int
    video_name: str
    duration_seconds: float
    thumbnail: str | None
