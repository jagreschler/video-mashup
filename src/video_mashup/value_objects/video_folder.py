from dataclasses import dataclass


@dataclass(frozen=True)
class VideoFolder:
    topic: str
    name: str
    video_paths: tuple[str, ...]
